"""Resolve the numeric choices for this authoring process."""
import json
import math
import os
from pathlib import Path

PRESET = Path(__file__).resolve().parents[1] / "config/presets/live-presentation.json"
KEYS = {"minimum_pt", "preferred_size_count", "maximum_family_count", "diagram_line_pt",
        "body_pt"}

def resolve(overrides):
    if not isinstance(overrides, dict) or overrides.keys() - KEYS:
        raise ValueError("Unknown presentation setting. Only numeric design defaults may be changed.")
    values = json.loads(PRESET.read_text(encoding="utf-8"))
    for key, value in overrides.items():
        if type(value) not in (float, int) or not math.isfinite(value) or value <= 0:
            raise ValueError(f"{key} requires a positive finite number")
        if key.endswith("count") and type(value) is not int:
            raise ValueError(f"{key} requires an integer")
        values[key] = value
    return values

settings_path = os.environ.get("PERSONAL_DESIGN_DEFAULTS")
ACTIVE = resolve(json.loads(Path(settings_path).read_text(encoding="utf-8")) if settings_path else {})
