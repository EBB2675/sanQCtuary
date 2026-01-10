from __future__ import annotations

from typing import Any


ATOMIC_NUMBERS = {
    "H": 1,
    "C": 6,
    "N": 7,
    "O": 8,
    "F": 9,
    "P": 15,
    "S": 16,
    "Cl": 17,
    "Br": 35,
    "I": 53,
}


def _total_electrons(atoms: list[dict[str, Any]], charge: int | None) -> int | None:
    total = 0
    for atom in atoms:
        element = str(atom.get("element"))
        atomic_number = ATOMIC_NUMBERS.get(element)
        if atomic_number is None:
            return None
        total += atomic_number
    if charge is not None:
        total -= charge
    return total


def run_sanity_checks(
    atoms: list[dict[str, Any]] | None,
    metadata: dict[str, Any] | None,
    datasets: list[dict[str, Any]],
    selected_ids: list[str],
) -> dict[str, Any]:
    warnings: list[dict[str, str]] = []
    info: list[dict[str, str]] = []
    orbital_ids = [d["id"] for d in datasets if d.get("type") == "orbital"]
    selected_orbitals = [d for d in datasets if d["id"] in selected_ids and d.get("type") == "orbital"]

    if len(selected_ids) != len(set(selected_ids)):
        warnings.append({"code": "duplicates", "message": "Duplicate datasets selected in active space."})

    if any(d.get("type") != "orbital" for d in datasets if d["id"] in selected_ids):
        warnings.append({"code": "non_orbital", "message": "Active space contains non-orbital datasets."})

    charge = None
    multiplicity = None
    total_electrons = None
    if metadata:
        charge = metadata.get("charge")
        multiplicity = metadata.get("multiplicity")
        total_electrons = metadata.get("total_electrons")

    if total_electrons is None and atoms is not None:
        total_electrons = _total_electrons(atoms, charge)

    if charge is None:
        warnings.append({"code": "missing_charge", "message": "Charge is missing; electron count may be incomplete."})
    if multiplicity is None:
        warnings.append({"code": "missing_multiplicity", "message": "Multiplicity is missing; spin checks limited."})

    n_orbitals = len(selected_orbitals)
    electrons_from_occ = 0
    occ_missing = False
    for orbital in selected_orbitals:
        occ = orbital.get("orbital", {}).get("occupation")
        if occ is None:
            occ_missing = True
        else:
            electrons_from_occ += occ

    cas_electrons = None if occ_missing else int(round(electrons_from_occ))
    cas = {"n_electrons": cas_electrons, "n_orbitals": n_orbitals}

    if occ_missing:
        warnings.append({"code": "missing_occupations", "message": "Orbital occupations missing; CAS electrons unknown."})

    if not selected_ids:
        info.append({"code": "empty", "message": "No active space selection yet."})

    if selected_orbitals and not orbital_ids:
        warnings.append({"code": "orbital_catalog_missing", "message": "No orbital datasets registered."})

    derived = {
        "total_electrons": total_electrons,
        "charge": charge,
        "multiplicity": multiplicity,
    }
    return {"cas": cas, "warnings": warnings, "info": info, "derived": derived}
