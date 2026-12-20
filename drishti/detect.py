import cv2, numpy as np
from . import ROOT, C


class Detector:
    def __init__(self):
        import onnxruntime as ort

        opt = ort.SessionOptions()
        opt.intra_op_num_threads = C["threads"]
        opt.enable_mem_pattern = False
        providers = [
            p
            for p in (
                "CUDAExecutionProvider",
                "DmlExecutionProvider",
                "CPUExecutionProvider",
            )
            if p in ort.get_available_providers()
        ]
        path = str(ROOT / "yolox_tiny.onnx")
        try:
            self.session = ort.InferenceSession(path, opt, providers=providers)
        except Exception:
            self.session = ort.InferenceSession(
                path, opt, providers=["CPUExecutionProvider"]
            )
        self.backend = self.session.get_providers()[0]
        inp = self.session.get_inputs()[0]
        self.name = inp.name
        self.size = inp.shape[-1]
        grids = []
        steps = []
        for stride in (8, 16, 32):
            n = self.size // stride
            grids.append(np.indices((n, n))[::-1].reshape(2, -1).T)
            steps.extend([stride] * n * n)
        self.grid = np.vstack(grids)
        self.step = np.array(steps)[:, None]

    def __call__(self, frame):
        h, w = frame.shape[:2]
        s = self.size
        r = s / max(h, w)
        img = np.full((s, s, 3), 114, np.uint8)
        img[: int(h * r), : int(w * r)] = cv2.resize(frame, (int(w * r), int(h * r)))
        a = self.session.run(
            None,
            {
                self.name: np.ascontiguousarray(
                    img.transpose(2, 0, 1)[None], dtype=np.float32
                )
            },
        )[0][0]
        xy = (a[:, :2] + self.grid) * self.step / r
        wh = np.exp(a[:, 2:4]) * self.step / r
        boxes = np.hstack((xy - wh / 2, wh))
        ids = a[:, 5:].argmax(1)
        scores = a[:, 4] * a[:, 5:].max(1)
        result = []
        for k, label in {
            0: "person",
            1: "bicycle",
            2: "car",
            3: "motorcycle",
            5: "bus",
            7: "truck",
        }.items():
            idx = np.flatnonzero((ids == k) & (scores >= C["detector_floor"]))
            if not len(idx):
                continue
            for i in cv2.dnn.NMSBoxes(
                boxes[idx].tolist(), scores[idx].tolist(), C["detector_floor"], C["nms"]
            ):
                j = idx[int(i)]
                x, y, b, d = boxes[j]
                result.append(
                    (
                        label,
                        float(scores[j]),
                        [max(0, x), max(0, y), min(w, x + b), min(h, y + d)],
                    )
                )
        return result
