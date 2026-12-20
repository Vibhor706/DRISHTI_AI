from . import C
from .conflict import conflict
from .uncertainty import padding
import math


def decide(
    distance, speed, window, blocked, margin=C["margin"], error=None, valid=True
):
    pad = margin + (padding() if error is None else error)
    if (
        not valid
        or window is None or len(window)!=2
        or blocked is None
        or not all(math.isfinite(a) for a in [distance, speed, *window, pad])
        or not C["speed_floor"] <= speed <= C["max_speed"]
        or window[0] > window[1]
    ):
        return dict(
            state="UNCERTAIN",
            event="tracking_failure",
            eta=None,
            interval=None,
            margin=pad,
            blocked=None,
        )
    eta = distance / speed
    return dict(
        state="WARN" if blocked and conflict(eta, window, pad) else "NO_ALERT",
        event="decision",
        eta=eta,
        interval=window,
        margin=pad,
        blocked=bool(blocked),
    )
