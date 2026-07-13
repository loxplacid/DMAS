"""Thin helpers for reading config.yaml without instantiating the full Pipeline."""

from pathlib import Path
from typing import Any, Dict

import yaml

_CONFIG_PATH = Path(__file__).resolve().parent / "config.yaml"


def _load_raw() -> Dict[str, Any]:
    with open(_CONFIG_PATH, encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def _quick_load_pipeline_stages() -> Dict[str, Any]:
    """Return the pipeline stages dict from config.yaml."""
    return _load_raw().get("pipeline", {})
