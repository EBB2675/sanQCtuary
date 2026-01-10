# src/sanqctuary/scf/pyscf_wrapper.py
from __future__ import annotations

from typing import Any, Dict

import numpy as np
from ase import Atoms
from pyscf import gto, scf

from sanqctuary.interfaces.base import Runner


def ase_to_pyscf(atoms: Atoms) -> str:
    """
    Convert an ASE Atoms object to a PySCF molecule string.
    """
    return "; ".join([f"{s} {p[0]} {p[1]} {p[2]}" for s, p in zip(atoms.get_chemical_symbols(), atoms.get_positions())])


class PySCFRunner(Runner):
    """
    A simple runner for performing RHF calculations using PySCF.
    """

    def __init__(self, basis: str = "sto-3g"):
        self.basis = basis

    def run(self, atoms: Atoms, **kwargs: Any) -> Dict[str, Any]:
        """
        Run an RHF calculation on the given ASE Atoms object.

        Parameters
        ----------
        atoms:
            ASE Atoms object representing the molecular system.
        kwargs:
            Additional keyword arguments for the PySCF calculation.
            Supported arguments are:
            - charge: int
            - spin: int (2S)

        Returns
        -------
        results:
            A dictionary containing the results of the calculation.
            The key "occupation_numbers" stores the orbital occupation numbers.
        """
        mol = gto.Mole()
        mol.atom = ase_to_pyscf(atoms)
        mol.basis = self.basis
        mol.charge = kwargs.get("charge", 0)
        mol.spin = kwargs.get("spin", 0)
        mol.build()

        mf = scf.RHF(mol)
        mf.kernel()

        # For a restricted Hartree-Fock calculation, the occupation numbers are
        # 1.0 for occupied orbitals and 0.0 for virtual orbitals for the purpose
        # of single-orbital entropy calculation.
        occupation_numbers = np.zeros(mf.mo_energy.shape)
        n_occ = mol.nelectron // 2
        occupation_numbers[:n_occ] = 1.0

        return {
            "mf": mf,
            "occupation_numbers": occupation_numbers,
        }
