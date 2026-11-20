"""Shared optimisation primitives."""

import numpy as np


def _projSimplex(w):
    """Euclidean projection onto the probability simplex (Duchi et al., 2008)."""
    u = np.sort(w)[::-1]
    cssv = np.cumsum(u)
    rho = np.nonzero(u * np.arange(1, len(w) + 1) > (cssv - 1))[0][-1]
    return np.maximum(w - (cssv[rho] - 1.0) / (rho + 1.0), 0.0)
