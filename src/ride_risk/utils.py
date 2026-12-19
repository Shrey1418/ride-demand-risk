from pathlib import Path

import yaml


def project_root() -> Path:
    return Path(__file__).resolve().parents[2]


def load_config(path: str = "config/config.yaml") -> dict:
    with open(project_root() / path, encoding="utf-8") as f:
        return yaml.safe_load(f)
