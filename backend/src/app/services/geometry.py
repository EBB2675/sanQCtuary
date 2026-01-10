from __future__ import annotations

from math import sqrt


COVALENT_RADII = {
    "H": 0.31,
    "C": 0.76,
    "N": 0.71,
    "O": 0.66,
    "F": 0.57,
    "P": 1.07,
    "S": 1.05,
    "Cl": 1.02,
    "Br": 1.20,
    "I": 1.39,
}


def infer_bonds(atoms: list[dict[str, float | str]]) -> list[dict[str, int]]:
    bonds: list[dict[str, int]] = []
    for i, atom_i in enumerate(atoms):
        elem_i = str(atom_i["element"])
        radius_i = COVALENT_RADII.get(elem_i)
        if radius_i is None:
            continue
        xi, yi, zi = float(atom_i["x"]), float(atom_i["y"]), float(atom_i["z"])
        for j in range(i + 1, len(atoms)):
            atom_j = atoms[j]
            elem_j = str(atom_j["element"])
            radius_j = COVALENT_RADII.get(elem_j)
            if radius_j is None:
                continue
            xj, yj, zj = float(atom_j["x"]), float(atom_j["y"]), float(atom_j["z"])
            dx, dy, dz = xi - xj, yi - yj, zi - zj
            dist = sqrt(dx * dx + dy * dy + dz * dz)
            if dist < 1.2 * (radius_i + radius_j):
                bonds.append({"i": i, "j": j})
    return bonds
