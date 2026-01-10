# src/sanqctuary/interfaces/base.py
from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any, Dict, Protocol

from ase import Atoms


class Runner(Protocol):
    """
    Protocol for a runner object that can execute a calculation.
    """

    def run(self, atoms: Atoms, **kwargs: Any) -> Dict[str, Any]:
        ...


class SanQCtuaryInterface(ABC):
    """
    Abstract base class for all sanQCtuary interfaces.
    """

    @abstractmethod
    def run(self, atoms: Atoms, **kwargs: Any) -> Dict[str, Any]:
        """
        Run the interface on a given ASE Atoms object.

        Parameters
        ----------
        atoms:
            ASE Atoms object representing the molecular system.
        kwargs:
            Additional keyword arguments for the specific interface.

        Returns
        -------
        results:
            A dictionary of results.
        """
        raise NotImplementedError
