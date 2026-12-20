"""Local workspace. Only the explicit model installer uses the network."""

import asyncio
import hashlib
import json
import logging
import os
import re
import shutil
import socket
import subprocess
import threading
import time
import urllib.request
import webbrowser
from pathlib import Path
from contextlib import asynccontextmanager
import av
import cv2
import imageio_ffmpeg
import numpy as np
import uvicorn
from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import FileResponse, StreamingResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.middleware.trustedhost import TrustedHostMiddleware
from . import ROOT, OUT, D, C
from . import studio_data as data
from .calibrate import solve, validate
from . import sim

log = logging.getLogger("studio")
home = ROOT / ".local"
home.mkdir(exist_ok=True)
ui = C["ui"]
limit = ui["limit_mb"] * 1048576
model = ROOT / "yolox_tiny.onnx"


def save(path, value):
    if path.name == "job.json":
        value = {k: v for k, v in value.items() if k != "thumb"}
    temp = path.with_suffix(".new")
    temp.write_text(
        json.dumps(value, allow_nan=False, separators=(",", ":")), encoding="utf8"
    )
    temp.replace(path)


def read(path, default=None):
    return json.loads(path.read_text(encoding="utf8")) if path.exists() else default


def cache(key):
    if not re.fullmatch("demo|[a-f0-9]{64}", key):
        raise HTTPException(400, "Invalid clip reference.")
    return home / key


def purge(all_files=False):
    for path in home.iterdir():
        if (
            all_files
            or path.name.endswith((".part", ".new"))
            or time.time() - path.stat().st_mtime > ui["retention_days"] * 86400
        ):
            if path.is_dir():
                shutil.rmtree(path)
            else:
                path.unlink(missing_ok=True)


def release_previews():
    """Keep the anonymous analysis available for a later hash match."""
    for marker in home.glob("*/session-only"):
        folder = marker.parent
        if not re.fullmatch("[0-9a-f]{64}",folder.name):
            continue
        try:
            for name in ("video.mp4","cover.jpg","privacy.mp4","render.part.mp4","blur.part.mp4"):
                (folder / name).unlink(missing_ok=True)
            meta = folder / "meta.json"
            if meta.exists():
                save(meta,dict(read(meta),name="Recording removed"))
            marker.unlink()
        except OSError:
            log.exception("Could not release preview. Retry at next start.")



state = read(home / "job.json", {"status": "idle"})
if state["status"] == "running":
    state.update(status="cancelled", stage="Interrupted. Start again.")
lock = threading.Lock()
cancel = threading.Event()
worker = None
server = None


class Cancel(Exception):
    pass


def update(**kw):
    if cancel.is_set():
        raise Cancel()
    state.update(kw)
    if kw.get("stage") or state.get("frames", 0) % 20 == 0:
        save(home / "job.json", state)


def reserve(key, task):
    if not lock.acquire(False):
        raise HTTPException(409, "A job is running. Wait or cancel it first.")
    cancel.clear()
    state.clear()
    state.update(key=key, task=task, status="running", stage="Starting", frames=0)
    save(home / "job.json", state)


def finish(status, stage):
    state.pop("thumb", None)
    state.update(status=status, stage=stage)
    save(home / "job.json", state)
    lock.release()


def start(key, task, fn, *args, reserved=False):
    global worker
    if not reserved:
        reserve(key, task)

    def work():
        try:
            fn(*args)
            finish("done", "Complete")
        except Cancel:
            finish("cancelled", "Cancelled")
        except Exception:
            log.exception("Job failed")
            msg = {
                "preview": "Unreadable recording. Try another local MP4 or WebM. Check free disk space and the bundled H.264 encoder.",
                "model": "Download failed. Copy the verified yolox_tiny.onnx from another computer into the project folder. See README.",
                "analysis": "Could not analyse this recording. Check model and calibration, then retry.",
            }
            finish(
                "error", msg.get(task, "Processing failed. Copy diagnostics and retry.")
            )

    worker = threading.Thread(target=work)
    worker.start()


@asynccontextmanager
async def lifecycle(app):
    release_previews()
    purge()
    for orphan in home.glob("*/*.part.mp4"):
        orphan.unlink(missing_ok=True)
    yield
    cancel.set()
    if worker:
        await asyncio.to_thread(worker.join)
    release_previews()


app = FastAPI(lifespan=lifecycle, docs_url=None, redoc_url=None, openapi_url=None)
app.add_middleware(
    TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost", "testserver"]
)


@app.middleware("http")
async def local(req, call):
    if req.method != "GET" and (
        req.headers.get("x-drishti") != "local"
        or req.headers.get("origin", "http://" + req.headers["host"])
        != "http://" + req.headers["host"]
    ):
        return JSONResponse({"detail": "Local requests only"}, 403)
    res = await call(req)
    res.headers["Cache-Control"] = "no-store"
    res.headers["X-Content-Type-Options"] = "nosniff"
    res.headers["Content-Security-Policy"] = (
        "default-src 'self'; object-src 'none'; frame-ancestors 'none'; img-src 'self' data: blob:; style-src 'self' 'unsafe-inline'; script-src 'self'"
        + (" 'unsafe-inline'" if req.url.path == "/styleguide" else "")
    )
    return res


@app.get("/")
def index():
    return FileResponse(ROOT / "web/index.html")


@app.get("/styleguide")
def styleguide():
    return FileResponse(ROOT / "web/styleguide.html")


@app.get("/api/info")
def info():
    return dict(
        limit=limit,
        model=model.exists(),
        presets=ui["presets"],
        days=ui["retention_days"],
        job=state.copy(),
        maxStop=ui["max_setback"],
        recent=[
            read(p)
            for p in sorted(home.glob("*/meta.json"), key=lambda f: -f.stat().st_mtime)
            if (p.parent / "video.mp4").is_file()
        ],
    )


@app.get("/api/progress")
async def progress():
    async def changes():
        while True:
            s = state.copy()
            yield "data: " + json.dumps(s) + "\n\n"
            if s.get("status") != "running":
                break
            await asyncio.sleep(0.22)

    return StreamingResponse(changes(), media_type="text/event-stream")


@app.post("/api/cancel")
def stop():
    cancel.set()
    return {}


@app.post("/api/quit")
def quit_app():
    cancel.set()
    if server:
        server.should_exit = True
    return {}


@app.post("/api/clear")
def clear():
    if not lock.acquire(False):
        raise HTTPException(409, "Cancel the active job first.")
    try:
        purge(True)
        state.clear()
        state.update(status="idle")
    finally:
        lock.release()
    return {}


def download():
    path = home / "weights.part"
    h = hashlib.sha256()
    try:
        with (
            urllib.request.urlopen(
                "https://github.com/Megvii-BaseDetection/YOLOX/releases/download/0.1.1rc0/yolox_tiny.onnx",
                timeout=25,
            ) as r,
            path.open("wb") as f,
        ):
            while chunk := r.read(262144):
                f.write(chunk)
                h.update(chunk)
                update(
                    stage="Downloading detector",
                    received=f.tell(),
                    total=int(r.headers.get("Content-Length", 0)),
                )
        if (
            h.hexdigest()
            != "427cc366d34e27ff7a03e2899b5e3671425c262ea2291f88bb942bc1cc70b0f7"
        ):
            raise ValueError()
        path.replace(model)
    finally:
        path.unlink(missing_ok=True)


@app.post("/api/model")
def install():
    start("", "model", download)
    return {}


def transcode(source, target, width):
    tmp = target.with_name("render.part.mp4")
    cmd = [
        imageio_ffmpeg.get_ffmpeg_exe(),
        "-nostdin",
        "-loglevel",
        "error",
        "-y",
        "-protocol_whitelist",
        "file",
        "-threads",
        "2",
        "-i",
        str(source),
        "-map",
        "0:v:0",
        "-an",
        "-vf",
        f"scale=w=min({width}\\,iw):h=-2:force_divisible_by=2:force_original_aspect_ratio=decrease,setsar=1",
        "-threads",
        "3",
        "-fps_mode",
        "vfr",
        "-c:v",
        "libx264",
        "-preset",
        "veryfast",
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        "-map_metadata",
        "-1",
        str(tmp),
    ]
    try:
        with subprocess.Popen(
            cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
        ) as proc:
            while proc.poll() is None:
                if cancel.wait(0.1):
                    proc.kill()
                    proc.wait()
                    raise Cancel()
            if proc.returncode:
                raise ValueError("encoder")
        tmp.replace(target)
    finally:
        tmp.unlink(missing_ok=True)


def meta(path):
    with av.open(str(path), options={"protocol_whitelist": "file"}) as a:
        s = a.streams.video[0]
        return dict(
            width=s.cctx.width,
            height=s.cctx.height,
            codec=s.codec_context.name,
            fps=float(s.average_rate or 0),
            duration=float(
                (s.duration or 0) * s.time_base or (a.duration or 0) / av.time_base
            ),
            frames=s.frames,
        )


def prepare(p, tmp, name):
    try:
        update(stage="Preparing preview…")
        p.mkdir(exist_ok=True)
        with tmp.open("rb") as f:
            header = f.read(16)
        if not (
            header.startswith((b"RIFF", b"\x1aE\xdf\xa3"))
            or header[4:8] in (b"ftyp", b"moov", b"wide", b"mdat", b"free")
        ):
            raise ValueError("container")
        a = meta(tmp)
        transcode(tmp, p / "video.mp4", ui["preview_width"])
        b = meta(p / "video.mp4")
        if not b["frames"]:
            raise ValueError("empty")
        with av.open(str(p / "video.mp4")) as v:
            img = next(v.decode(video=0)).to_ndarray(format="bgr24")
            (p / "cover.jpg").write_bytes(
                cv2.imencode(
                    ".jpg",
                    cv2.resize(img, (320, max(1, int(320 * b["height"] / b["width"])))),
                )[1].tobytes()
            )
        save(
            p / "meta.json",
            dict(key=p.name, name=name, size=tmp.stat().st_size, original=a, **b),
        )
    finally:
        tmp.unlink(missing_ok=True)


@app.post("/api/upload")
async def upload(request: Request):
    name = urllib.parse.unquote(request.headers.get("x-name", ""))[:255]
    if Path(name).suffix.lower() not in (
        ".mov",
        ".m4v",
        ".mp4",
        ".mkv",
        ".avi",
        ".webm",
    ):
        raise HTTPException(400, "Unsupported video type.")
    if int(request.headers.get("content-length", 0)) > limit:
        raise HTTPException(413, "File exceeds the configured size limit.")
    reserve("", "preview")
    tmp = home / "upload.part"
    h = hashlib.sha256()
    try:
        with tmp.open("wb") as f:
            async for buf in request.stream():
                if cancel.is_set():
                    raise Cancel()
                if f.tell() + len(buf) > limit:
                    raise HTTPException(413, "File too large.")
                h.update(buf)
                f.write(buf)
        if not tmp.stat().st_size:
            raise HTTPException(400, "The file is empty.")
    except BaseException:
        tmp.unlink(missing_ok=True)
        finish("error", "Upload interrupted or empty.")
        raise
    key = h.hexdigest()
    p = cache(key)
    state.update(key=key)
    p.mkdir(exist_ok=True)
    marker = p / "session-only"
    if request.headers.get("x-keep-preview") == "yes":
        marker.unlink(missing_ok=True)
    else:
        marker.touch()
    if (p / "meta.json").exists() and (p / "video.mp4").exists():
        tmp.unlink()
        finish("done", "Cached recording")
    else:
        start(key, "preview", prepare, p, tmp, name, reserved=True)
    return dict(key=key)


def demo():
    p = home / "demo"
    p.mkdir(exist_ok=True)
    update(stage="Generating synthetic encounter")
    sim.movie()
    transcode(OUT / "demo.mp4", p / "video.mp4", ui["preview_width"])
    update(stage="Evaluating synthetic cases")
    import contextlib
    import io

    with contextlib.redirect_stdout(io.StringIO()):
        sim.generate()
    data.example(p)
    save(
        p / "meta.json",
        dict(
            key="demo",
            name="College crossing",
            size=(p / "video.mp4").stat().st_size,
            **meta(p / "video.mp4"),
        ),
    )


@app.post("/api/demo")
def builtin():
    start("demo", "demo", demo)
    return {}


@app.get("/api/{key}/media/{name}")
def media(key, name):
    if name not in ("video.mp4", "cover.jpg", "privacy.mp4"):
        raise HTTPException(404)
    if not (cache(key) / name).is_file():
        raise HTTPException(404, "Recording expired.")
    return FileResponse(cache(key) / name)


@app.get("/api/{key}/meta")
def metadata(key):
    p = cache(key)
    return dict(
        meta=read(p / "meta.json"),
        site=read(p / "site.json"),
        summary=read(p / "summary.json"),
    )


@app.post("/api/{key}/calibrate")
def calibration(key, body: dict):
    try:
        p = cache(key)
        w = float(body["width"])
        l = float(body["length"])
        q = body["points"]
        if not np.isfinite([w, l]).all() or not 0 < w or not 0 < l or len(q) != 4:
            raise ValueError()
        ground = [[0, 0], [w, 0], [w, l], [0, l]]
        h, err = solve(q, ground)
        if body.get("grid"):
            return dict(matrix=np.linalg.inv(h).tolist(), error=err)
        m = read(p / "meta.json")
        site = dict(
            size=[m["width"], m["height"]],
            pixels=q,
            metres=ground,
            crossing=q,
            **{k: body[k] for k in ["lane", "stop", "approach", "walk"]},
        )
        validate(site)
        if not lock.acquire(False):
            raise HTTPException(409, "Wait for the running job.")
        try:
            if site != read(p / "site.json"):
                for file in ("summary.json", "privacy.mp4"):
                    (p / file).unlink(missing_ok=True)
                shutil.rmtree(p / "blocks", ignore_errors=True)
            save(p / "site.json", site)
            save(home / "camera.json", dict(body, size=site["size"]))
        finally:
            lock.release()
        return dict(error=err)
    except (ValueError, KeyError, TypeError, cv2.error, np.linalg.LinAlgError):
        raise HTTPException(
            400,
            "Check dimensions and corner order. Avoid collinear or overlapping points. Check the fit error.",
        )


@app.get("/api/camera")
def camera():
    return read(home / "camera.json")


@app.post("/api/{key}/start")
def start_analysis(key, body: dict):
    p = cache(key)
    site = None if body.get("skip") else read(p / "site.json")
    if not model.exists():
        raise HTTPException(400, "Install the detector first.")
    preset = body.get("preset")
    if preset not in ui["presets"] or not (p / "meta.json").exists() or key == "demo":
        raise HTTPException(400, "Select a recording and preset.")
    start(key, "analysis", data.analyse, p, site, preset, update)
    return {}


@app.get("/api/{key}/results/{block}")
def results(key, block: int):
    return FileResponse(
        cache(key) / "blocks" / f"{block}.json", media_type="application/json"
    )


@app.get("/api/{key}/sweep")
def sweep(key, event: int = -1):
    return data.sweep(cache(key), event)


@app.get("/api/{key}/export/{kind}")
def export(key, kind: str):
    return data.export(cache(key), kind)


app.mount("/assets", StaticFiles(directory=ROOT / "web"))


def main():
    global server
    logging.basicConfig(filename=ROOT / "studio.log", level=logging.INFO)
    with socket.socket() as sk:
        sk.bind(("127.0.0.1", 0))
        port = sk.getsockname()[1]
    url = f"http://127.0.0.1:{port}"
    print("Drishti • open " + url + "  |  Ctrl+C to close", flush=True)
    log.info("Serving %s", url)
    server = uvicorn.Server(
        uvicorn.Config(
            app, host="127.0.0.1", port=port, access_log=False, log_level="warning"
        )
    )
    if not os.getenv("DRISHTI_HEADLESS"):
        threading.Timer(1, webbrowser.open, args=[url]).start()
    try:
        server.run()
    except KeyboardInterrupt:
        log.info("Closed by operator")


@app.post("/api/{key}/privacy")
def blur(key):
    p = cache(key)
    if not (p / "summary.json").exists():
        raise HTTPException(400, "Run analysis first.")
    start(key, "privacy", data.privacy, p, update)
    return {}


@app.get("/api/labels")
def labels():
    return dict(table=data.compare_labels(home))


@app.post("/api/{key}/label")
def label(key, body: dict):
    from datetime import date

    p = cache(key)
    try:
        date.fromisoformat(body["day"])
        if (
            key == "demo"
            or body["truth"] not in ["none", "visible", "hidden"]
            or body["condition"] not in D["condition_noise"]
            or body["split"] not in ("test", "tuning")
        ):
            raise ValueError()
        if (
            body["visible"] != None
            and not 0 <= body["visible"] <= read(p / "meta.json")["duration"]
        ):
            raise ValueError()
    except Exception:
        raise HTTPException(400, "Check day, conditions and visibility timestamp.")
    for f in home.glob("*/review.json"):
        a = read(f)
        if a["day"] == body["day"] and a["split"] != body["split"]:
            raise HTTPException(400, "Keep recordings from one day in one split.")
    if (p / "review.json").exists():
        raise HTTPException(
            400, "Review already saved. Use the separate adjudication workflow."
        )
    save(
        p / "review.json",
        {n: body[n] for n in ["day", "condition", "split", "truth", "visible"]},
    )
    return {}


if __name__ == "__main__":
    main()
