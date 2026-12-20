import argparse, sys, subprocess
from pathlib import Path
from . import ROOT, OUT


def main():
    p = argparse.ArgumentParser(description="Drishti | local research prototype")
    p.add_argument(
        "action", choices=["calibrate", "run", "whatif", "sim", "eval", "app", "label"]
    )
    p.add_argument("--source")
    p.add_argument("--site", type=Path, default=ROOT / "site.json")
    p.add_argument("--limit", type=int, default=0)
    p.add_argument("--mode", choices=["shadow", "live-sim"], default="shadow")
    p.add_argument("--manifest", type=Path)
    p.add_argument("--labels", type=Path)
    p.add_argument("--split", choices=["tuning", "test"], default="test")
    a = p.parse_args()
    if a.action in ("calibrate", "run"):
        if not a.source:
            p.error("--source required")
        if "://" in a.source and not a.source.lower().startswith("rtsp://"):
            p.error("Select a local file or camera.")
        if a.action == "calibrate":
            from .calibrate import calibrate

            calibrate(a.source, a.site)
        else:
            from .pipeline import run

            print(
                "REAL-VIDEO",
                run(a.source, a.site, a.mode, a.limit, a.mode == "live-sim"),
            )
    elif a.action == "whatif":
        from .whatif import sweep

        sweep()
    elif a.action == "eval" and a.manifest:
        from .review import evaluate

        evaluate(a.manifest, a.labels, a.split)
    elif a.action in ("sim", "eval"):
        from .sim import generate, movie

        generate()
        if a.action == "sim":
            from .whatif import sweep

            movie()
            sweep()
    elif a.action == "app":
        from .studio import main as launch

        launch()
    else:
        target = "label.py"
        subprocess.run(
            [
                sys.executable,
                "-m",
                "streamlit",
                "run",
                str(ROOT / "drishti" / target),
                "--server.address=127.0.0.1",
                "--browser.gatherUsageStats=false",
            ],
            cwd=ROOT,
            check=True,
        )


if __name__ == "__main__":
    main()
