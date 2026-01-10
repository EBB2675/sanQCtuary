from __future__ import annotations

import re
from pathlib import Path


def detect_dataset_type(filename: str) -> str:
    lower = filename.lower()
    if "spin" in lower:
        return "spin_density"
    if "diff" in lower or "delta" in lower:
        return "difference_density"
    if "nto" in lower:
        return "nto"
    if "rho" in lower or "density" in lower:
        return "electron_density"
    return "orbital"


def derive_label(filename: str, dataset_type: str, index_hint: int | None = None) -> str:
    stem = Path(filename).stem
    mo_match = re.search(r"mo[_-]?(\d+)", stem, re.IGNORECASE)
    if mo_match:
        return f"MO{int(mo_match.group(1))}"
    if stem.upper().startswith("MO") and stem[2:].isdigit():
        return f"MO{int(stem[2:])}"
    if dataset_type == "electron_density":
        return "rho"
    if dataset_type == "spin_density":
        return "spin"
    if dataset_type == "difference_density":
        return "delta_rho"
    if dataset_type == "nto":
        return stem if stem else "NTO"
    if index_hint is not None:
        return f"MO{index_hint}"
    return stem or dataset_type
