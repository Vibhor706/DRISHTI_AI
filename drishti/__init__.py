from pathlib import Path
import yaml

ROOT = Path(__file__).resolve().parents[1]
C = yaml.safe_load((ROOT / "config.yaml").read_text())
D = C["demo"]
OUT = ROOT / "out"
