import pytest, json
from drishti import review


def test_split(tmp_path, monkeypatch):
    monkeypatch.setattr(review, "OUT", tmp_path)
    p = tmp_path / "rows.csv"
    labels = tmp_path / "labels.csv"
    (tmp_path / "test").write_text("abc")
    (tmp_path / "x").write_text("xyz")
    (tmp_path / "event").write_text(
        json.dumps(dict(timestamp=1, latency=0.1, state="WARN", simple="WARN"))
    )
    labels.write_text("clip,truth,visible,duration\na,hidden,2,4\n")
    text = "clip,day,condition,split,video,events\na,2026-01-01,rain,test,test,event\n"
    p.write_text(text)
    review.evaluate(p, labels, "test")
    assert "insufficient data" in (tmp_path / "real.md").read_text()
    for day, video in [("01", "x"), ("02", "test")]:
        p.write_text(text + f"b,2026-01-{day},rain,tuning,{video},event\n")
        with pytest.raises(ValueError):
            review.manifest(p)


def test_blind():
    from streamlit.testing.v1 import AppTest

    app = AppTest.from_file("../drishti/label.py").run()
    assert not app.exception
