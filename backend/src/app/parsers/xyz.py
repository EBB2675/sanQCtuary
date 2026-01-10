from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class XYZResult:
    atoms: list[dict[str, float | str]]
    comment: str


def parse_xyz(text: str) -> XYZResult:
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    if len(lines) < 2:
        raise ValueError("XYZ content is too short.")
    try:
        count = int(lines[0])
    except ValueError as exc:
        raise ValueError("XYZ first line must be atom count.") from exc
    comment = lines[1]
    atom_lines = lines[2:]
    if len(atom_lines) != count:
        raise ValueError(f"XYZ atom count mismatch: expected {count}, got {len(atom_lines)}.")
    atoms: list[dict[str, float | str]] = []
    for line in atom_lines:
        parts = line.split()
        if len(parts) != 4:
            raise ValueError(f"Invalid XYZ atom line: {line}")
        element = parts[0]
        try:
            x, y, z = (float(parts[1]), float(parts[2]), float(parts[3]))
        except ValueError as exc:
            raise ValueError(f"Invalid coordinates in line: {line}") from exc
        atoms.append({"element": element, "x": x, "y": y, "z": z})
    return XYZResult(atoms=atoms, comment=comment)
