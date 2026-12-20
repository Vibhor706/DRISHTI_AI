from drishti import sim


def test_batch(tmp_path, monkeypatch):
    monkeypatch.setattr(sim, "OUT", tmp_path)
    a = sim.generate()
    b = sim.generate()
    assert [(r["truth"], r["state"]) for r in a] == [
        (r["truth"], r["state"]) for r in b
    ]
    assert {r["state"] for r in a} == {"WARN", "NO_ALERT", "UNCERTAIN"}
    assert all(not r["unknown"] or r["event"] == "tracking_failure" for r in a)
