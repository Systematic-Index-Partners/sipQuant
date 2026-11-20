"""Shared helpers for dimensionality reduction."""

import numpy as np


def _sqDist(X):
    """Pairwise squared Euclidean distances between rows of X."""
    sq = np.sum(X ** 2, axis=1)
    return np.maximum(sq[:, None] + sq[None, :] - 2.0 * X @ X.T, 0.0)


def _eigDesc(S, nComponents):
    """Leading nComponents eigenpairs of a symmetric matrix, descending."""
    eigVals, eigVecs = np.linalg.eigh(S)
    idx = np.argsort(eigVals)[::-1][:nComponents]
    return eigVals[idx], eigVecs[:, idx]
