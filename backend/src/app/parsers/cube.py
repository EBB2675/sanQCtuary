from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np


@dataclass(frozen=True)
class CubeData:
    atoms: list[dict[str, float | int]]
    origin: list[float]
    axis_vectors: list[list[float]]
    dims: list[int]
    values: np.ndarray


def parse_cube(path: Path) -> CubeData:
    with path.open("r", encoding="utf-8", errors="ignore") as handle:
        _comment1 = handle.readline()
        _comment2 = handle.readline()
        header = handle.readline().split()
        if len(header) < 4:
            raise ValueError("Cube header missing atom count and origin.")
        atom_count = int(header[0])
        origin = [float(header[1]), float(header[2]), float(header[3])]
        dims: list[int] = []
        axis_vectors: list[list[float]] = []
        for _ in range(3):
            parts = handle.readline().split()
            if len(parts) < 4:
                raise ValueError("Cube axis line missing entries.")
            dims.append(int(parts[0]))
            axis_vectors.append([float(parts[1]), float(parts[2]), float(parts[3])])
        if any(dim <= 1 for dim in dims):
            raise ValueError("Cube dims must be > 1 in each axis.")
        atoms: list[dict[str, float | int]] = []
        for _ in range(abs(atom_count)):
            parts = handle.readline().split()
            if len(parts) < 5:
                raise ValueError("Cube atom line missing entries.")
            atoms.append(
                {
                    "atomic_number": int(float(parts[0])),
                    "charge": float(parts[1]),
                    "x": float(parts[2]),
                    "y": float(parts[3]),
                    "z": float(parts[4]),
                }
            )
        if atom_count < 0:
            orbital_numbers: list[str] = []
            while not orbital_numbers:
                line = handle.readline()
                if not line:
                    raise ValueError("Cube file missing orbital index line.")
                orbital_numbers = line.split()
            try:
                orbital_count = int(float(orbital_numbers[0]))
            except ValueError as exc:
                raise ValueError("Cube orbital index line is invalid.") from exc
            remaining = orbital_numbers[1:]
            while len(remaining) < orbital_count:
                line = handle.readline()
                if not line:
                    raise ValueError("Cube file missing orbital indices.")
                remaining.extend(line.split())
        values = []
        for line in handle:
            values.extend(line.split())
        total = int(np.prod(dims))
        if len(values) < total:
            raise ValueError(f"Cube values mismatch: expected {total}, got {len(values)}.")
        if len(values) > total:
            values = values[:total]
        data = np.array([float(val) for val in values], dtype=np.float32)
        data = data.reshape(tuple(dims))
    return CubeData(atoms=atoms, origin=origin, axis_vectors=axis_vectors, dims=dims, values=data)


def cube_stats(values: np.ndarray) -> dict[str, float]:
    min_val = float(np.min(values))
    max_val = float(np.max(values))
    mean_val = float(np.mean(values))
    std_val = float(np.std(values))
    max_abs = float(max(abs(min_val), abs(max_val)))
    return {
        "min": min_val,
        "max": max_val,
        "mean": mean_val,
        "std": std_val,
        "max_abs": max_abs,
    }
