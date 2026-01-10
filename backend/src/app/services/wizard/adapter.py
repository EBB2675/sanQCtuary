from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from sanqctuary.config_wizard import FullCIGroup, HoleConstraint, ParticleConstraint, generate_configurations


@dataclass(frozen=True)
class WizardContext:
    orbitals: list[dict[str, Any]]


def _sorted_orbitals(orbitals: list[dict[str, Any]]) -> list[dict[str, Any]]:
    def sort_key(item: dict[str, Any]) -> tuple[int, str]:
        mo_index = item.get("orbital", {}).get("mo_index")
        label = item.get("label") or ""
        return (mo_index if isinstance(mo_index, int) else 99999, label)

    return sorted(orbitals, key=sort_key)


def _orbital_id_map(orbitals: list[dict[str, Any]]) -> dict[int, str]:
    ordered = _sorted_orbitals(orbitals)
    return {idx: orbital["id"] for idx, orbital in enumerate(ordered)}


def defaults(context: WizardContext, total_electrons: int | None, multiplicity: int | None) -> dict[str, int | None]:
    orbitals = _sorted_orbitals(context.orbitals)
    norb = len(orbitals)
    return {
        "nel": total_electrons,
        "norb": norb,
        "mult": multiplicity or 1,
    }


def run_wizard(context: WizardContext, payload: dict[str, Any]) -> dict[str, Any]:
    id_map = _orbital_id_map(context.orbitals)
    hole_constraints: list[HoleConstraint] = []
    for constraint in payload.get("hole_constraints", []):
        hole_constraints.append(
            HoleConstraint(
                orbitals=tuple(constraint.get("orbitals", [])),
                max_holes=constraint.get("max_holes"),
                exact_holes=constraint.get("exact_holes"),
            )
        )
    particle_constraints: list[ParticleConstraint] = []
    for constraint in payload.get("particle_constraints", []):
        particle_constraints.append(
            ParticleConstraint(
                orbitals=tuple(constraint.get("orbitals", [])),
                max_particles=constraint.get("max_particles"),
                exact_particles=constraint.get("exact_particles"),
            )
        )
    full_ci_groups: list[FullCIGroup] = []
    for group in payload.get("full_ci_groups", []):
        full_ci_groups.append(FullCIGroup(orbitals=tuple(group.get("orbitals", []))))

    configs = generate_configurations(
        nel=payload["nel"],
        norb=payload["norb"],
        mult=payload["mult"],
        hole_constraints=hole_constraints,
        particle_constraints=particle_constraints,
        full_ci_groups=full_ci_groups,
    )

    groups: list[dict[str, Any]] = []
    for idx, group in enumerate(hole_constraints):
        groups.append(
            {
                "name": f"Hole group {idx + 1}",
                "dataset_ids": [id_map[i] for i in group.orbitals if i in id_map],
            }
        )
    for idx, group in enumerate(particle_constraints):
        groups.append(
            {
                "name": f"Particle group {idx + 1}",
                "dataset_ids": [id_map[i] for i in group.orbitals if i in id_map],
            }
        )
    for idx, group in enumerate(full_ci_groups):
        groups.append(
            {
                "name": f"Full CI group {idx + 1}",
                "dataset_ids": [id_map[i] for i in group.orbitals if i in id_map],
            }
        )

    proposed = sorted({dataset_id for group in groups for dataset_id in group["dataset_ids"]})
    if not proposed:
        proposed = list(id_map.values())[: payload.get("norb", 0)]

    return {
        "groups": groups,
        "proposed_active_space_dataset_ids": proposed,
        "diagnostics": {"configuration_count": len(configs)},
    }
