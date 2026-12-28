"""Exercise enable/disable config (TASK12): plain JSON at data/config.json.

A missing, unreadable or invalid file means "everything enabled". Unknown
ids inside the file are ignored so configs stay compatible across versions.
"""

import json
import os
from typing import Set

from core.registry import catalog_keys

DEFAULT_CONFIG_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "data", "config.json")


def load(path: str = DEFAULT_CONFIG_PATH) -> Set[str]:
    """Return the set of enabled config keys.

    Falls back to all catalog keys when the file is missing or invalid.
    Unknown ids are ignored. Note: a key absent from a saved config means
    disabled — to default *new* catalog entries to on, the saved file
    would need to record which keys it knew about; out of scope for TASK12.
    """
    try:
        with open(path) as f:
            data = json.load(f)
        enabled = set(data["enabled"])
    except (OSError, ValueError, KeyError, TypeError):
        return set(catalog_keys())
    known = set(catalog_keys())
    return enabled & known


def save(enabled: Set[str], path: str = DEFAULT_CONFIG_PATH) -> None:
    """Write the enabled set as sorted JSON for easy diffing/review."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        json.dump({"enabled": sorted(enabled)}, f, indent=2)
        f.write("\n")