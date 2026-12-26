"""Load and validate DataSentry YAML configuration."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

import yaml

logger = logging.getLogger(__name__)

DEFAULT_CONFIG_PATH = Path(__file__).resolve().parent.parent / "config" / "profiling_rules.yaml"


def load_config(path: Path | None = None) -> dict[str, Any]:
    """Load profiling rules from YAML; merge with built-in defaults on missing keys."""
    config_path = path or DEFAULT_CONFIG_PATH
    defaults: dict[str, Any] = {
        "version": 1,
        "dataset": {"sample_top_values_limit": 10, "duplicate_sample_limit": 20},
        "quality": {
            "required_fields": [],
            "primary_key": [],
            "allowed_values": {},
            "regex_patterns": {},
            "custom_sql": [],
        },
        "anomaly": {
            "enabled": False,
            "iqr_multiplier": 1.5,
            "z_score_threshold": 3.0,
            "business_thresholds": {},
        },
        "nyc_taxi": {"enabled": False},
    }
    if not config_path.is_file():
        logger.warning("Config file not found at %s; using defaults", config_path)
        return defaults

    with config_path.open(encoding="utf-8") as handle:
        loaded = yaml.safe_load(handle) or {}

    return _deep_merge(defaults, loaded)


def _deep_merge(base: dict[str, Any], overlay: dict[str, Any]) -> dict[str, Any]:
    result = dict(base)
    for key, value in overlay.items():
        if isinstance(value, dict) and isinstance(result.get(key), dict):
            result[key] = _deep_merge(result[key], value)
        else:
            result[key] = value
    return result