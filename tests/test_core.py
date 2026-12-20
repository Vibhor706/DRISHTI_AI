from drishti.alerts import decide
from drishti.geometry import visibility, bus
from math import isclose


def test_t1():
    d = decide(30, 15, (1.6, 2.5), True, 0.3, 0)
    assert d["eta"] == 2 and d["state"] == "WARN"


def test_t2():
    assert decide(30, 15, (0, 0.8), True, 1.19, 0)["state"] == "NO_ALERT"
    assert decide(30, 15, (0, 0.8), True, 1.5, 0)["state"] == "WARN"
    assert decide(30, 15, (1.6, 2.5), False, 0.3, 0)["state"] == "NO_ALERT"


def test_t3():
    d = decide(30, 15, None, True, 0.3, 0)
    assert (d["state"], d["event"]) == ("UNCERTAIN", "tracking_failure")


def test_t4():
    a, b = [visibility(bus(i), 60, 3) / 15 for i in (2, 12)]
    assert all(abs(x - y) < 0.001 for x, y in zip([a, b, b - a], [0.267, 1.6, 1.333]))
    for length in [4, 10, 18]:
        for edge in [0.5, 1, 2]:
            assert isclose(
                visibility(bus(5, length, edge), 60, 3), 5 * 3 / edge, abs_tol=0.0001
            )
