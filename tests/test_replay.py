from drishti.whatif import replay, bus


def test_reblock():
    assert (
        replay([(0, (3, 1), (0, 0)), (1, (3, 8), (0, 0)), (2, (3, 1), (0, 0))], bus(2))
        == 2
    )
    assert replay([(0, (3, 8), (0, 0))], bus(2)) is None
