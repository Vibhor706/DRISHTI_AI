def conflict(eta, interval, margin):
    a, b = interval
    return 0 <= eta and a - margin <= eta <= b + margin


def interval(x, v, limits):
    if v == 0:
        return None
    return sorted((z - x) / v for z in limits)
