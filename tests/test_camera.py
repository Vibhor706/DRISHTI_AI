import pytest
from drishti.calibrate import solve
from drishti.pipeline import Monitor
from drishti.privacy import paths


def rect(x, y, w, h):
    return [[x, y], [x + w, y], [x + w, y + h], [x, y + h]]


def site():
    return dict(
        pixels=rect(0, 0, 100, 400),
        metres=rect(-4, -4, 10, 40),
        lane=rect(64, 25, 12, 330),
        crossing=rect(17, 30, 79, 20),
        stop=rect(30, 60, 25, 120),
        approach=rect(64, 110, 12, 100),
        walk=rect(5, 25, 40, 25),
        size=[100, 400],
    )


def test_calibration():
    s = site()
    assert solve(s["pixels"], s["metres"])[1] < 1e-7
    with pytest.raises(ValueError):
        solve([[0, 0]] * 4, s["metres"])


def tracks(i):
    y = 340 - 6 * i
    x = 38 + i * 0.6
    return [
        ("person", 0.95, [63, y - 32, 77, y]),
        ("motorcycle", 0.95, [60, y - 22, 80, y]),
        ("person", 0.9, [x - 6, 16, x + 6, 40]),
        ("bus", 0.9, [30, 55, 55, 180]),
    ]


def test_pipeline():
    m = Monitor(site(), 25)
    for i in range(8):
        d, a = m.process(tracks(i), i / 25)
    assert d["state"] == "WARN", d
    assert set(paths(a, 0)[0]) == {"id", "timestamp", "class", "x", "y"}
    assert m.process([], 8 / 25)[0]["event"] == "tracking_failure"


def test_health():
    import numpy as np
    from drishti.health import Health

    s = site()
    s["size"] = [600, 500]
    h = Health(s)
    f = np.random.default_rng(2027).integers(0, 256, (500, 600, 3), dtype="uint8")
    assert h.check(f, []) == ""
    assert h.check(f * 0, [])
    assert h.check(f, [("bus", 0.9, [0, 0, 100, 300])]) == "approach blocked"
    assert h.check(np.roll(f, 18, axis=1), []) == "camera moved"
    assert h.check(f, []) == "recalibration required"


def test_baseline_without_bus():
    m = Monitor(site(), 25)
    for i in range(8):
        d, _ = m.process(tracks(i)[:-1], i / 25)
    assert d["simple"] == "WARN" and d["state"] == "UNCERTAIN"


def test_missing_rider():
    m = Monitor(site(), 25)
    for i in range(8):
        d, _ = m.process(tracks(i)[2:], i / 25)
        assert d["state"] == "UNCERTAIN" and d["event"] == "tracking_failure"
