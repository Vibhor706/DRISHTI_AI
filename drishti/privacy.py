def paths(tracks, t):
    return [
        dict(
            id=a["id"], timestamp=t, x=a["xy"][0], y=a["xy"][1], **{"class": a["kind"]}
        )
        for a in tracks
        if "xy" in a
    ]
