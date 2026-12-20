import math
from shapely.geometry import LineString, Polygon
from . import D


def bus(b, length=D["bus_length"], edge=D["edge"]):
    l = D["left"]
    return [(l, b), (edge, b), (edge, b + length), (l, b + length)]


def blocked(r, p, poly):
    if len(poly)<3 or not all(math.isfinite(v) for pt in [r,p,*poly] for v in pt):return None
    shape=Polygon(poly)
    if not shape.is_valid or shape.area<=0:return None
    return bool(LineString([r,p]).intersects(shape))


def visibility(poly, start, x):
    # Search outwards from the crossing to the first occlusion.
    lo, hi = 0.0, start
    if not blocked((x, start), (0, 0), poly):
        return start
    for _ in range(48):
        m = (lo + hi) / 2
        if blocked((x, m), (0, 0), poly):
            hi = m
        else:
            lo = m
    return lo
