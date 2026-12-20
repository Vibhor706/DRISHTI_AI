import threading
import av
import pytest
from fastapi.testclient import TestClient
from drishti import studio as st


@pytest.fixture
def client(tmp_path, monkeypatch):
    for name, value in dict(
        home=tmp_path,
        state={"status": "idle"},
        cancel=threading.Event(),
        worker=None,
        model=tmp_path / "missing.onnx",
        OUT=tmp_path,
    ).items():
        monkeypatch.setattr(st, name, value)
    for mod in [st.data, st.sim]:
        monkeypatch.setattr(mod, "OUT", tmp_path)
    with TestClient(st.app, headers={"x-drishti": "local"}) as c:
        yield c


def done():
    st.worker.join(45)
    assert st.state["status"] == "done", st.state


def test_offline(client):
    assert client.get("/").is_success and client.get("/styleguide").is_success
    assert client.post("/api/demo").is_success
    done()
    p = st.home / "demo"
    v = p / "video.mp4"
    assert (
        client.get(
            "/api/demo/media/video.mp4", headers={"Range": "bytes=0-15"}
        ).status_code
        == 206
    )
    rows = client.get("/api/demo/export/json").json()["frames"]
    assert rows[0]["state"] == "WARN"
    assert client.get("/api/demo/sweep").json()["curve"][12][1] > 0
    assert client.post("/api/demo/privacy").is_success
    done()
    for f in (v, p / "privacy.mp4"):
        b = f.read_bytes()
        assert 0 < b.index(b"moov") < b.index(b"mdat")
        with av.open(str(f)) as movie:
            assert movie.streams.video[0].codec_context.name == "h264"
            assert [
                float(x.time)
                for x in movie.decode(video=0)
                if x.format.name == "yuv420p"
            ] == pytest.approx([r["t"] for r in rows])
    assert client.post("/api/clear").is_success and not v.exists()


def test_invalid(client, monkeypatch):
    monkeypatch.setattr(st, "limit", 8)
    for name, b, code in [
        ("x.exe", b"x", 400),
        ("x.mov", b"", 400),
        ("x.mp4", b"0" * 9, 413),
        ("x.mp4", b"bad", 200),
    ]:
        assert (
            client.post("/api/upload", headers={"x-name": name}, content=b).status_code
            == code
        )
    st.worker.join()
    assert st.state["status"] == "error" and not (st.home / "upload.part").exists()
    assert (
        client.post("/api/demo", headers={"origin": "https://example.org"}).status_code
        == 403
    )
    assert client.post("/api/demo/start", json={}).status_code == 400


def test_busy(client):
    st.reserve("demo", "preview")
    try:
        st.update(stage="Working", thumb="PRIVATE")
        assert "PRIVATE" not in (st.home / "job.json").read_text()
        assert client.post("/api/demo").status_code == 409
        assert client.post("/api/clear").status_code == 409
        client.post("/api/cancel")
        with pytest.raises(st.Cancel):
            st.update(frames=1)
    finally:
        st.finish("cancelled", "Cancelled")


def test_calibration_cache_and_blind_split(client):
    body = dict(
        day="2026-12-20", condition="rain", truth="none", visible=None, split="test"
    )
    for key in ["a" * 64, "b" * 64]:
        p = st.home / key
        p.mkdir()
        st.save(p / "meta.json", dict(width=100, height=100, duration=2))
        res = client.post("/api/" + key + "/label", json=body)
        assert res.status_code == (200 if key.startswith("a") else 400)
        body["split"] = "tuning"
    api = "/api/" + key + "/calibrate"
    q = [[10, 90], [80, 90], [80, 10], [10, 10]]
    assert (
        client.post(
            api, json=dict(width=7, length=8, points=[q[0]] * 4, grid=True)
        ).status_code
        == 400
    )
    st.save(p / "summary.json", {})
    res = client.post(
        api, json=dict(width=7, length=8, points=q, lane=q, stop=q, approach=q, walk=q)
    )
    assert res.json()["error"] < 1e-6
    assert not (p / "summary.json").exists()
    assert client.post(api, json=client.get("/api/camera").json()).status_code == 200


def test_session_preview_removal(client):
    key = 'c' * 64
    p = st.home / key
    p.mkdir()
    for name in ('cover.jpg','video.mp4','privacy.mp4'):
        (p / name).write_bytes(b'test')
    st.save(p / 'meta.json', {'name':'private.mp4', 'key':key,'duration':8})
    st.save(p / 'summary.json', {'kind':'REAL-VIDEO'})
    (p / 'session-only').touch()
    st.release_previews()
    assert not any(p.glob('*.mp4')) and not (p/'cover.jpg').exists()
    assert 'private.mp4' not in (p/'meta.json').read_text()
    assert (p/'summary.json').exists()
    assert client.get('/api/info').json()['recent']==[]


def test_preview_opt_in(client):
    p = st.home / ('d'*64)
    p.mkdir()
    (p/'video.mp4').write_bytes(b'test')
    st.release_previews()
    assert (p/'video.mp4').exists()
