"""Rank-based dependence measures."""

import numpy as np


def _ranks(a):
    """Ordinal ranks starting at 1."""
    return np.argsort(np.argsort(a)) + 1.0


def tailDependence(data, threshold=0.1):
    """Empirical lower and upper tail dependence coefficients.

    Parameters
    ----------
    data : array-like
        (T x 2) array of observations or uniforms.
    threshold : float
        Probability threshold defining the tail region.

    Returns
    -------
    dict
        ``lower`` and ``upper`` tail dependence in [0, 1] and the ``threshold`` used.
    """
    data = np.asarray(data, dtype=float)
    u = np.column_stack([_ranks(data[:, j]) for j in range(data.shape[1])]) / (data.shape[0] + 1.0)
    q = float(threshold)
    lower = np.mean((u[:, 0] < q) & (u[:, 1] < q)) / (q + 1e-16)
    upper = np.mean((u[:, 0] > 1.0 - q) & (u[:, 1] > 1.0 - q)) / (q + 1e-16)
    return {'lower': float(np.clip(lower, 0.0, 1.0)),
            'upper': float(np.clip(upper, 0.0, 1.0)),
            'threshold': q}


def kendallTau(x, y):
    """Kendall's tau rank correlation, computed over all pairs in O(n^2).

    Parameters
    ----------
    x, y : array-like
        Samples of equal length.

    Returns
    -------
    float
        Tau in [-1, 1].
    """
    x = np.asarray(x, dtype=float)
    y = np.asarray(y, dtype=float)
    n = len(x)
    sign = np.sign(np.subtract.outer(x, x) * np.subtract.outer(y, y))
    return float(np.clip(np.triu(sign, 1).sum() / (n * (n - 1) // 2 + 1e-16), -1.0, 1.0))


def spearmanRho(x, y):
    """Spearman rank correlation via the rank-difference formula.

    Parameters
    ----------
    x, y : array-like
        Samples of equal length.

    Returns
    -------
    float
        Rho in [-1, 1].
    """
    n = len(x)
    d2 = np.sum((_ranks(np.asarray(x, dtype=float)) - _ranks(np.asarray(y, dtype=float))) ** 2)
    return float(np.clip(1.0 - 6.0 * d2 / (n * (n * n - 1.0) + 1e-16), -1.0, 1.0))
