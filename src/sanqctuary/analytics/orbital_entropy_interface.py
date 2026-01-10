# src/sanqctuary/analytics/orbital_entropy_interface.py
from __future__ import annotations

from typing import Any, Dict

from ase import Atoms

from sanqctuary.interfaces.base import Runner, SanQCtuaryInterface

from .orbital_entropy import shannon_entropy


class OrbitalEntropy(SanQCtuaryInterface):
    """
    Interface for calculating orbital entropies.
    """

    def __init__(self, embedder: Runner):
        self.embedder = embedder

    def run(self, atoms: Atoms, **kwargs: Any) -> Dict[str, Any]:
        """
        Calculate orbital entropies from embedding.

        Parameters
        ----------
        atoms:
            ASE Atoms object representing the molecular system.
        kwargs:
            Additional keyword arguments for the embedder.

        Returns
        -------
        results:
            A dictionary containing the orbital entropies.
            The key "s" stores the single-orbital entropies.
        """
        embedding = self.embedder.run(atoms, **kwargs)
        occupation_numbers = embedding["occupation_numbers"]
        s = shannon_entropy(occupation_numbers)
        return {"s": s}
