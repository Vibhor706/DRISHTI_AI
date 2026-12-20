from shapely.geometry import box
from . import C


class Roles:
    def __init__(self):
        self.streak = {}

    def assign(self, tracks):
        counts = {}
        for tr in tracks:
            if tr["kind"] != "person":
                continue
            a = box(*tr["box"])
            ident = tr["id"]
            pairs = [
                (a.intersection(box(*z["box"])).area / max(a.area, 1), z["id"], z)
                for z in tracks
                if z["kind"] in ("motorcycle", "bicycle")
            ]
            if pairs and max(pairs)[0] >= C["role_overlap"]:
                _, key, bike = max(pairs)
                k = (ident, key)
                counts[k] = self.streak.get(k, 0) + 1
                tr["confidence"] = min(tr["confidence"], bike["confidence"])
                if counts[k] >= C["role_frames"]:
                    tr["kind"] = "rider"
                    tr["contact"] = bike["box"]
                    tr["vehicle"] = bike["kind"]
                    continue
            tr["kind"] = "pedestrian"
        self.streak = counts
        return tracks
