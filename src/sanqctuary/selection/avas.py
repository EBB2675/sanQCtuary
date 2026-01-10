# src/sanqctuary/selection/avas.py
from __future__ import annotations

from __future__ import annotations

from typing import Any, Dict

from ase import Atoms
from pyscf.mcscf.avas import avas

from sanqctuary.interfaces.base import Runner, SanQCtuaryInterface


class AVAS(SanQCtuaryInterface):
    """
    Atomic Valence Active Space (AVAS) interface.
    """

    def __init__(self, embedder: Runner, ao_labels: list[str]):
        self.embedder = embedder
        self.ao_labels = ao_labels

    def run(self, atoms: Atoms, **kwargs: Any) -> Dict[str, Any]:
        """
        Perform an AVAS calculation.

        Parameters
        ----------
        atoms:
            ASE Atoms object representing the molecular system.
        kwargs:
            Additional keyword arguments for the embedder.

        Returns
        -------
        results:
            A dictionary containing the results of the AVAS calculation.
        """
        # 1. Run SCF calculation
        embedding = self.embedder.run(atoms, **kwargs)
        mf = embedding["mf"]

        # 2. Perform AVAS calculation using pyscf
        n_cas, n_core, mo_cas = avas(mf, self.ao_labels)

        # The `avas` function returns a new set of MOs that are rotated
        # and ordered as (core, active, virtual). We need to find which
        # of our original MOs correspond to the new active MOs.
        import numpy as np

        mo_original = mf.mo_coeff
        overlap = mf.get_ovlp()

        # Project the new active orbitals onto the original orbitals
        active_mo_new = mo_cas[:, n_core : n_core + n_cas]
        projection = mo_original.T @ overlap @ active_mo_new

        # Find the original orbitals with the largest projection
        active_space_orbitals = np.argmax(np.abs(projection), axis=0).tolist()

        return {
            "n_cas": n_cas,
            "mo_cas": mo_cas,
            "active_space_orbitals": active_space_orbitals,
        }

