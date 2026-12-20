import cv2, numpy as np
from shapely.geometry import Polygon, box
from shapely.ops import unary_union
from . import C


class Health:
    def __init__(self, site):
        self.zones = [Polygon(site[k]) for k in ("approach", "walk")]
        self.key = None
        self.orb = cv2.ORB_create()
        self.moved = False
        w, h = site["size"]
        self.mask = np.full((h, w), 255, np.uint8)
        for k in ["approach", "walk", "lane", "crossing", "stop"]:
            cv2.fillPoly(self.mask, [np.array(site[k], np.int32)], 0)
        self.frame = box(0, 0, w, h)

    def check(self, f, raw):
        grey = cv2.cvtColor(f, cv2.COLOR_BGR2GRAY)
        if grey.std() < C["min_texture"]:
            return "lens blocked or low contrast"
        if self.moved:
            return "recalibration required"
        kp, desc = self.orb.detectAndCompute(grey, self.mask)
        if desc is None or len(kp) < C["min_matches"]:
            return "insufficient static features"
        if self.key is None:
            self.key, self.desc = kp, desc
        matches = cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=True).match(
            self.desc, desc
        )
        moves = [
            np.subtract(kp[m.trainIdx].pt, self.key[m.queryIdx].pt)
            for m in matches
            if m.distance < C["match_distance"]
        ]
        if len(moves) < C["min_matches"]:
            return "camera alignment unknown"
        if np.median(np.linalg.norm(moves, axis=1)) > C["max_shift_px"]:
            self.moved = True
            return "camera moved"
        cover = unary_union([box(*b) for l, s, b in raw if l == "bus"])
        for z in self.zones:
            if (
                not self.frame.covers(z)
                or cover.intersection(z).area / z.area > C["max_coverage_loss"]
            ):
                return "approach blocked"
        return ""
