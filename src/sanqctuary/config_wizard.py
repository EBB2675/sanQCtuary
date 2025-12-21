from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, List, Sequence, Tuple


def _normalize_orbitals(orbitals: Sequence[int]) -> Tuple[int, ...]:
    if not orbitals:
        raise ValueError("Orbital groups must contain at least one index.")
    normalized = tuple(sorted(set(orbitals)))
    if any(idx < 0 for idx in normalized):
        raise ValueError(f"Orbital indices must be non-negative. Received {orbitals}.")
    return normalized


@dataclass(frozen=True)
class HoleConstraint:
    orbitals: Tuple[int, ...]
    max_holes: int | None = None
    exact_holes: int | None = None

    def __post_init__(self) -> None:
        if self.max_holes is not None and self.exact_holes is not None:
            raise ValueError("Specify either max_holes or exact_holes, not both.")
        if self.max_holes is None and self.exact_holes is None:
            raise ValueError("HoleConstraint requires max_holes or exact_holes.")

        normalized = _normalize_orbitals(self.orbitals)
        object.__setattr__(self, "orbitals", normalized)

        limit = self.max_holes if self.max_holes is not None else self.exact_holes
        max_allowed = 2 * len(self.orbitals)
        if limit is not None and (limit < 0 or limit > max_allowed):
            raise ValueError(f"Hole count must be within [0, {max_allowed}] for orbitals {self.orbitals}.")

    def required_minimum(self) -> int:
        limit = self.max_holes if self.max_holes is not None else self.exact_holes
        return 2 * len(self.orbitals) - int(limit)

    def feasible(self, sum_known: int, remaining_unassigned: int) -> bool:
        required_min = self.required_minimum()
        max_total_possible = sum_known + 2 * remaining_unassigned
        if max_total_possible < required_min:
            return False
        if self.exact_holes is not None:
            min_total_possible = sum_known
            return min_total_possible <= required_min <= max_total_possible
        return True

    def satisfied(self, total: int) -> bool:
        required_min = self.required_minimum()
        if self.exact_holes is not None:
            return total == required_min
        return total >= required_min and total <= 2 * len(self.orbitals)


@dataclass(frozen=True)
class ParticleConstraint:
    orbitals: Tuple[int, ...]
    max_particles: int | None = None
    exact_particles: int | None = None

    def __post_init__(self) -> None:
        if self.max_particles is not None and self.exact_particles is not None:
            raise ValueError("Specify either max_particles or exact_particles, not both.")
        if self.max_particles is None and self.exact_particles is None:
            raise ValueError("ParticleConstraint requires max_particles or exact_particles.")

        normalized = _normalize_orbitals(self.orbitals)
        object.__setattr__(self, "orbitals", normalized)

        limit = self.max_particles if self.max_particles is not None else self.exact_particles
        max_allowed = 2 * len(self.orbitals)
        if limit is not None and (limit < 0 or limit > max_allowed):
            raise ValueError(f"Particle count must be within [0, {max_allowed}] for orbitals {self.orbitals}.")

    def target(self) -> int | None:
        return self.exact_particles

    def feasible(self, sum_known: int, remaining_unassigned: int) -> bool:
        if self.max_particles is not None and sum_known > self.max_particles:
            return False
        if self.exact_particles is not None:
            max_total_possible = sum_known + 2 * remaining_unassigned
            return sum_known <= self.exact_particles <= max_total_possible
        return True

    def satisfied(self, total: int) -> bool:
        if self.exact_particles is not None:
            return total == self.exact_particles
        return total <= int(self.max_particles)


@dataclass(frozen=True)
class FullCIGroup:
    orbitals: Tuple[int, ...]

    def __post_init__(self) -> None:
        normalized = _normalize_orbitals(self.orbitals)
        object.__setattr__(self, "orbitals", normalized)


def _validate_orbital_indices(norb: int, *groups: Iterable[Sequence[int]]) -> None:
    for group in groups:
        for orbitals in group:
            for idx in orbitals:
                if idx < 0 or idx >= norb:
                    raise ValueError(f"Orbital index {idx} is out of range for norb={norb}.")


def _constraint_bounds(constraint: HoleConstraint | ParticleConstraint) -> tuple[int, int]:
    if isinstance(constraint, HoleConstraint):
        lower = constraint.required_minimum()
        upper = 2 * len(constraint.orbitals)
        if constraint.exact_holes is not None:
            upper = lower
        return lower, upper

    if constraint.exact_particles is not None:
        return constraint.exact_particles, constraint.exact_particles
    return 0, int(constraint.max_particles)


def _validate_constraint_compatibility(constraints: list[HoleConstraint | ParticleConstraint]) -> None:
    for i, first in enumerate(constraints):
        for second in constraints[i + 1 :]:
            if set(first.orbitals) == set(second.orbitals):
                lower1, upper1 = _constraint_bounds(first)
                lower2, upper2 = _constraint_bounds(second)
                if lower1 > upper2 or lower2 > upper1:
                    raise ValueError(f"Conflicting constraints defined on orbitals {first.orbitals}.")


def _is_spin_allowed(configuration: Sequence[int], mult: int) -> bool:
    if mult < 1:
        raise ValueError("Spin multiplicity (mult) must be at least 1.")
    n_singly = sum(1 for occ in configuration if occ == 1)
    target = mult - 1
    if n_singly < target:
        return False
    return (n_singly - target) % 2 == 0


def _constraint_partial_feasible(
    configuration: Sequence[int],
    constraint: HoleConstraint | ParticleConstraint,
    norb: int,
) -> bool:
    assigned = len(configuration)
    sum_known = sum(configuration[i] for i in constraint.orbitals if i < assigned)
    remaining = sum(1 for i in constraint.orbitals if i >= assigned and i < norb)
    return constraint.feasible(sum_known, remaining)


def _constraint_fully_satisfied(configuration: Sequence[int], constraint: HoleConstraint | ParticleConstraint) -> bool:
    total = sum(configuration[i] for i in constraint.orbitals)
    return constraint.satisfied(total)


def generate_configurations(
    nel: int,
    norb: int,
    mult: int,
    hole_constraints: Iterable[HoleConstraint] | None = None,
    particle_constraints: Iterable[ParticleConstraint] | None = None,
    full_ci_groups: Iterable[FullCIGroup] | None = None,
) -> list[Tuple[int, ...]]:
    """
    Enumerate all configurations satisfying electron count, spin multiplicity,
    and orbital constraints.
    """
    hole_constraints = list(hole_constraints or [])
    particle_constraints = list(particle_constraints or [])
    full_ci_groups = list(full_ci_groups or [])

    if nel < 0 or norb <= 0:
        raise ValueError("nel must be non-negative and norb must be positive.")
    if nel > 2 * norb:
        raise ValueError(f"Total electrons nel={nel} exceed maximum capacity of 2*norb={2*norb}.")

    all_constraints: list[HoleConstraint | ParticleConstraint] = hole_constraints + particle_constraints
    _validate_orbital_indices(norb, (c.orbitals for c in all_constraints), (g.orbitals for g in full_ci_groups))
    _validate_constraint_compatibility(all_constraints)

    configs: list[Tuple[int, ...]] = []

    def search(idx: int, remaining_electrons: int, current: List[int]) -> None:
        if remaining_electrons < 0:
            return
        remaining_slots = norb - idx
        if remaining_electrons > 2 * remaining_slots:
            return

        for constraint in all_constraints:
            if not _constraint_partial_feasible(current, constraint, norb):
                return

        if idx == norb:
            if remaining_electrons != 0:
                return
            if not all(_constraint_fully_satisfied(current, c) for c in all_constraints):
                return
            if not _is_spin_allowed(current, mult):
                return
            configs.append(tuple(current))
            return

        for occ in (0, 1, 2):
            current.append(occ)
            search(idx + 1, remaining_electrons - occ, current)
            current.pop()

    search(0, nel, [])

    if not configs:
        raise ValueError("No configuration satisfies the provided constraints.")

    return configs


def format_orca_casscf_block(
    configurations: Iterable[Sequence[int]],
    nel: int,
    norb: int,
    mult: int,
) -> str:
    """
    Format configurations into an ORCA %casscf block.
    """
    formatted_configs: list[str] = []
    for cfg in configurations:
        if len(cfg) != norb:
            raise ValueError(f"Configuration length {len(cfg)} does not match norb={norb}.")
        if sum(cfg) != nel:
            raise ValueError(f"Configuration {cfg} violates total electron count nel={nel}.")
        formatted = "{" + " ".join(str(val) for val in cfg) + "}"
        formatted_configs.append(f"    {formatted}")

    if not formatted_configs:
        raise ValueError("At least one configuration is required to format an ORCA block.")

    block = [
        "%casscf",
        "  refs",
        *formatted_configs,
        "  end",
        "",
        f"  nel {nel}",
        f"  norb {norb}",
        f"  mult {mult}",
        "end",
    ]
    return "\n".join(block)
