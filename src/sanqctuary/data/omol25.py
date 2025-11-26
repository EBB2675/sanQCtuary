from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, Iterator, Optional, Sequence

from ase import Atoms
from fairchem.core.datasets import AseDBDataset


@dataclass
class OMol25Filters:
    """
    Simple filter specification for selecting molecules from an OMol25 shard.

    All fields are optional. If a field is None, it is ignored.
    """

    max_atoms: Optional[int] = None
    charge: Optional[int] = None         # total charge
    multiplicity: Optional[int] = None   # spin multiplicity, 2S+1
    allowed_atomic_numbers: Optional[Sequence[int]] = None  # Z values
    limit: Optional[int] = None          # maximum number of systems to yield


class OMol25Fetcher:
    """
    Thin wrapper around fairchem's AseDBDataset for OMol25 shards.

    Parameters
    ----------
    src:
        Path to an OMol25 LMDB / ase-db shard or directory.
        Typical examples are paths like:

            /data/omol25/train
            /data/omol25/val
            /data/omol25/test

    Notes
    -----
    Each entry is exposed as an ASE `Atoms` object. In the OMol25 setup used
    by fairchem, charge and spin multiplicity are stored in `atoms.info` under
    the keys "charge" and "spin".
    """

    def __init__(self, src: str | Path) -> None:
        self.src = Path(src)
        self._dataset = AseDBDataset({"src": str(self.src)})

    @property
    def size(self) -> int:
        """Total number of entries in the underlying shard."""
        return len(self._dataset)

    def _passes_filters(self, atoms: Atoms, flt: OMol25Filters) -> bool:
        """Return True if the given Atoms object satisfies all active filters."""
        if flt.max_atoms is not None and len(atoms) > flt.max_atoms:
            return False

        info = atoms.info or {}

        if flt.charge is not None:
            q = info.get("charge")
            if q is None or int(q) != flt.charge:
                return False

        if flt.multiplicity is not None:
            # OMol25 uses "spin" for multiplicity 
            m = info.get("spin") or info.get("multiplicity")
            if m is None or int(m) != flt.multiplicity:
                return False

        if flt.allowed_atomic_numbers is not None:
            allowed = set(int(z) for z in flt.allowed_atomic_numbers)
            zs = atoms.get_atomic_numbers()
            if any(int(z) not in allowed for z in zs):
                return False

        return True

    def iter_indices(self) -> range:
        """
        Convenience helper to iterate over raw indices of the underlying dataset.
        """
        return range(self.size)

    def iter_atoms(
        self,
        filters: Optional[OMol25Filters] = None,
        *,
        shuffle: bool = False,
    ) -> Iterator[Atoms]:
        """
        Iterate over ASE Atoms objects satisfying the given filters.

        Parameters
        ----------
        filters:
            Selection criteria. If None, no filtering is applied.
        shuffle:
            If True, iterate in a random order (in-memory shuffling of indices).
        """
        flt = filters or OMol25Filters()

        indices: Iterable[int]
        if shuffle:
            import random

            idxs = list(range(self.size))
            random.shuffle(idxs)
            indices = idxs
        else:
            indices = range(self.size)

        yielded = 0
        for i in indices:
            atoms = self._dataset.get_atoms(i)

            if not self._passes_filters(atoms, flt):
                continue

            yield atoms
            yielded += 1

            if flt.limit is not None and yielded >= flt.limit:
                break

    def get_atoms(self, index: int) -> Atoms:
        """Return the ASE Atoms object at a given index without any filtering."""
        return self._dataset.get_atoms(index)