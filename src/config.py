"""Read config.yaml and turn its paths into absolute paths."""
from pathlib import Path

import yaml

DEFAULT_CONFIG = Path(__file__).resolve().parents[1] / "config.yaml"


def load_config(path=None):
    path = Path(path) if path else DEFAULT_CONFIG
    with open(path, encoding="utf-8") as f:
        cfg = yaml.safe_load(f)
    root = path.resolve().parent
    cfg["root"] = root
    cfg["paths"] = {key: root / value for key, value in cfg["paths"].items()}
    return cfg
