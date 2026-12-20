"""Offline readiness check. Does not open recordings, cameras or network connections."""
import importlib.metadata as metadata
import platform
import shutil
import subprocess
import sys
from pathlib import Path

root = Path(__file__).resolve().parent


def check():
    print("Drishti local setup check")
    print(platform.system(), platform.machine(), platform.python_version())
    print("Free disk %.1f GiB" % (shutil.disk_usage(root).free / 2**30))
    errors = []
    for line in (root / 'requirements.txt').read_text().splitlines():
        if '==' not in line:
            continue
        name, version = line.strip().split('==')
        try:
            actual = metadata.version(name)
        except metadata.PackageNotFoundError:
            actual = 'missing'
        if actual != version:
            errors.append(f'{name} expected {version}, found {actual}')
    if errors:
        print(*errors, sep='\n')
        print("Run start.bat to install or repair the local packages.")
        return 1
    import av
    import cv2
    import imageio_ffmpeg
    import onnxruntime as ort
    import fastapi
    print('PyAV', av.__version__, 'OpenCV', cv2.__version__, 'FastAPI',fastapi.__version__)
    print('ONNX providers', ', '.join(ort.get_available_providers()))
    print('Optional detector file', 'present' if (root / 'yolox_tiny.onnx').is_file() else 'absent, synthetic demo available')
    subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(),'-nostdin','-v','error','-f','lavfi','-i','color=size=64x64','-frames:v','1','-c:v','libx264','-pix_fmt','yuv420p','-f','null','-'],check=True,timeout=20)
    print("Package versions, core imports and H.264 encoder passed.")
    return 0


if __name__ == '__main__':
    try:
        sys.exit(check())
    except Exception as error:
        print("Setup check failed", type(error).__name__, str(error))
        sys.exit(1)
