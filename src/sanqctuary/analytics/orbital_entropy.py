# src/sanqctuary/analytics/orbital_entropy.py
from __future__ import annotations

import numpy as np


def shannon_entropy(
    n: np.ndarray,
    tol: float = 1e-9,
) -> np.ndarray:
    r"""
    Calculate the Shannon entropy for a set of orbital occupation numbers.

    The single-orbital entropy is given by:

        s_i = -n_i * log(n_i) - (1-n_i) * log(1-n_i)

    Parameters
    ----------
    n:
        Orbital occupation numbers, assumed to be in the range [0, 1].
    tol:
        Small tolerance to avoid log(0) errors.

    Returns
    -------
    s:
        Single-orbital entropies, a 1D array of the same size as n.
    """
    s = np.zeros_like(n)

    # Avoid log(0) for n_i = 0 or 1
    mask_zero = np.abs(n) > tol
    mask_one = np.abs(1.0 - n) > tol

    # Contribution from -n_i * log(n_i)
    s[mask_zero] -= n[mask_zero] * np.log(n[mask_zero])

    # Contribution from -(1-n_i) * log(1-n_i)
    s[mask_one] -= (1.0 - n[mask_one]) * np.log(1.0 - n[mask_one])

    return s
