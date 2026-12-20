import numpy as np, cv2, json
from shapely.geometry import Polygon
from . import ROOT, C


def project(h, p):
    v = h @ np.array([*p, 1.0])
    if abs(v[2]) < np.finfo(float).eps:
        raise ValueError("horizon")
    return (v[:2] / v[2]).tolist()


def solve(pixel, world):
    a = np.asarray(pixel, float)
    b = np.asarray(world, float)
    if len(a) < 4 or a.shape != b.shape or not np.isfinite([a, b]).all():
        raise ValueError("invalid reference points")
    h, _ = cv2.findHomography(a, b, 0)
    if (
        h is None
        or not np.isfinite(h).all()
        or np.linalg.cond(h) > C["calibration_condition"]
    ):
        raise ValueError("singular calibration")
    errors = np.linalg.norm(np.array([project(h, p) for p in a]) - b, axis=1)
    rms = float(np.sqrt(np.mean(errors**2)))
    if rms > C["calibration_limit_m"]:
        raise ValueError(f"RMS {rms:.4f} m over limit")
    return h, rms


def validate(site):
    width, height = site["size"]
    if not all(type(x) is int and x > 0 for x in [width, height]):
        raise ValueError("image size")
    h, err = solve(site["pixels"], site["metres"])
    for name in ["lane", "crossing", "stop", "approach", "walk"]:
        p = Polygon(site[name])
        if not all(0 <= x <= width and 0 <= y <= height for x, y in site[name]):
            raise ValueError("polygon bounds")
        if not p.is_valid or p.area <= 0:
            raise ValueError(name)
    if not Polygon(site["lane"]).intersects(Polygon(site["crossing"])):
        raise ValueError("lane misses crossing")
    return h, err


def calibrate(src, path):
    import tkinter as tk
    from tkinter import simpledialog

    cap = cv2.VideoCapture(int(src) if src.isdigit() else src)
    ok, img = cap.read()
    cap.release()
    if not ok:
        raise ValueError("Cannot open source")
    H, W = img.shape[:2]
    scale = min(1, 1120 / W, 650 / H)
    win = tk.Tk()
    win.title("Drishti | Site calibration")
    msg = tk.Label(win)
    msg.pack()
    pic = tk.PhotoImage(
        data=cv2.imencode(".png", cv2.resize(img, None, fx=scale, fy=scale))[
            1
        ].tobytes()
    )
    canvas = tk.Canvas(win, width=pic.width(), height=pic.height())
    canvas.pack()
    canvas.create_image(0, 0, image=pic, anchor="nw")
    data = dict(size=[W, H], pixels=[], metres=[])
    stages = ["pixels", "lane", "crossing", "stop", "approach", "walk"]
    points = []

    def click(e):
        if stages[0] == "pixels":
            value = simpledialog.askstring(
                "Survey", "Enter measured x,y in metres", parent=win
            )
            try:
                x, y = map(float, value.split(","))
                data["metres"].append([x, y])
            except (AttributeError, ValueError):
                return
        points.append([e.x / scale, e.y / scale])
        canvas.create_oval(e.x - 4, e.y - 4, e.x + 4, e.y + 4, fill="yellow")
        if len(points) > 1 and stages[0] != "pixels":
            canvas.create_line(
                *(np.array(points[-2:]).flatten() * scale), fill="yellow", width=2
            )

    def advance():
        if len(points) < 4:
            return
        name = stages[0]
        try:
            if name == "pixels":
                _, err = solve(points, data["metres"])
                print("RMS metres", err)
            elif not Polygon(points).is_valid:
                raise ValueError("Invalid polygon")
        except ValueError as e:
            msg.config(text=f"{e}. Close and retry.")
            return
        stages.pop(0)
        data[name] = points.copy()
        points.clear()
        if stages:
            msg.config(text="Outline " + stages[0] + " in order (4+ clicks), then Next")
        else:
            try:
                validate(data)
            except ValueError as e:
                msg.config(text=str(e))
                win.destroy()
                return
            path.write_text(json.dumps(data))
            win.destroy()

    msg.config(
        text="Click 4+ surveyed reference points. Use x across the lane and y upstream, crossing at y=0."
    )
    canvas.bind("<Button-1>", click)
    tk.Button(win, text="Next / finish", command=advance).pack()
    win.mainloop()
