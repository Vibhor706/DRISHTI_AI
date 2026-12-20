"""Download only the named public model. No data or video downloads."""

from pathlib import Path
import hashlib, urllib.request

ROOT = Path(__file__).resolve().parent
url = "https://github.com/Megvii-BaseDetection/YOLOX/releases/download/0.1.1rc0/yolox_tiny.onnx"
target = ROOT / "yolox_tiny.onnx"
data = (
    target.read_bytes()
    if target.exists()
    else urllib.request.urlopen(url, timeout=180).read()
)
if (
    hashlib.sha256(data).hexdigest()
    != "427cc366d34e27ff7a03e2899b5e3671425c262ea2291f88bb942bc1cc70b0f7"
):
    raise SystemExit("Wrong model checksum. Inspect the official release.")
if not target.exists():
    target.write_bytes(data)
print("YOLOX-Tiny verified")
