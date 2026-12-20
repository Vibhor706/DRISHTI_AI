from test_camera import site, tracks
from drishti.pipeline import Monitor, run
from drishti import sim
import json


def test_missing_confidence():
    m = Monitor(site(), 25)
    for i in range(8):
        m.process(tracks(i), i / 25)
    raw = tracks(8)
    a, _, b = raw[2]
    raw[2] = (a, 0.2, b)
    d, _ = m.process(raw, 8 / 25)
    assert d["state"] == "UNCERTAIN"


def test_invalid_site(tmp_path, monkeypatch):
    monkeypatch.setattr(sim, "OUT", tmp_path)
    sim.movie()

    class Fake:
        backend = "SYNTHETIC"

        def __call__(self, frame):
            return tracks(0)

    result = run(
        str(tmp_path / "demo.mp4"),
        tmp_path / "invalid",
        limit=3,
        folder=tmp_path,
        detector=Fake(),
    )
    assert result["states"] == {"UNCERTAIN": 3}
    assert not (tmp_path / "paths.jsonl").read_text()
    assert all(
        json.loads(row)["event"] == "tracking_failure"
        for row in (tmp_path / "events.jsonl").read_text().splitlines()
    )


def test_bad_rms():
    import pytest
    from drishti.calibrate import solve

    s = site()
    with pytest.raises(ValueError):
        solve(s["pixels"] + [[50, 200]], s["metres"] + [[50, 80]])
