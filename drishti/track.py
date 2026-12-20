from trackers import ByteTrackTracker
import supervision as sv
import numpy as np
from . import C
from uuid import uuid4


class Tracks:
    def __init__(self, fps):
        self.fps = fps
        self.byclass = {}
        self.ids = {}

    def update(self, raw, t):
        out = []
        for label in {a for a, _, _ in raw} | set(self.byclass):
            if label not in self.byclass:
                self.byclass[label] = ByteTrackTracker(
                    frame_rate=self.fps,
                    lost_track_buffer=C["track_buffer"],
                    track_activation_threshold=C["min_confidence"],
                    high_conf_det_threshold=C["min_confidence"],
                    minimum_iou_threshold=C["min_iou"],
                    minimum_consecutive_frames=C["track_hits"],
                )
            rows = [(s, b) for a, s, b in raw if a == label]
            data = sv.Detections(
                xyxy=np.asarray([b for _, b in rows], np.float32).reshape(-1, 4),
                confidence=np.asarray([s for s, _ in rows], np.float32),
            )
            tracked = self.byclass[label].update(data, timestamp=t)
            for i, b in enumerate(tracked.xyxy):
                key = int(tracked.tracker_id[i])
                if key < 0:
                    continue
                uid = self.ids.setdefault((label, key), uuid4().hex)
                out.append(
                    dict(
                        id=uid,
                        kind=label,
                        box=list(map(float, b)),
                        confidence=float(tracked.confidence[i]),
                    )
                )
        return out
