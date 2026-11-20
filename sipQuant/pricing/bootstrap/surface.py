"""Volatility surface container and interpolation."""

import numpy as np


def volSurface(strikes, tenors, vols):
    """Volatility surface container.

    Parameters
    ----------
    strikes : array-like
        (nK,) strikes.
    tenors : array-like
        (nT,) tenors.
    vols : array-like
        (nT, nK) implied volatility matrix.

    Returns
    -------
    dict
        strikes (nK,), tenors (nT,), vols (nT, nK), atmVols (nT,) taken at the
        middle strike.

    Raises
    ------
    ValueError
        If ``vols`` does not have shape (nT, nK).
    """
    strikes = np.asarray(strikes, dtype=float)
    tenors = np.asarray(tenors, dtype=float)
    vols = np.asarray(vols, dtype=float)
    if vols.shape != (len(tenors), len(strikes)):
        raise ValueError(
            f"vols shape {vols.shape} does not match (nTenors={len(tenors)}, nStrikes={len(strikes)})."
        )
    return {'strikes': strikes, 'tenors': tenors, 'vols': vols,
            'atmVols': vols[:, len(strikes) // 2].copy()}


def _bracket(grid, x):
    """Lower bracketing index and upper weight of x on a sorted grid, clamped to its bounds."""
    x = float(np.clip(x, grid[0], grid[-1]))
    i = int(np.clip(np.searchsorted(grid, x), 1, len(grid) - 1))
    span = grid[i] - grid[i - 1]
    return i - 1, (x - grid[i - 1]) / span if span > 0 else 0.0


def interpVol(surface, strike, tenor):
    """Bilinear interpolation of implied volatility, clamped to the grid.

    Parameters
    ----------
    surface : dict
        As returned by ``volSurface``.
    strike : float
        Strike to evaluate.
    tenor : float
        Tenor to evaluate.

    Returns
    -------
    float
        Interpolated implied volatility.
    """
    t, wT = _bracket(surface['tenors'], tenor)
    k, wK = _bracket(surface['strikes'], strike)
    v = surface['vols']
    return float((1.0 - wT) * ((1.0 - wK) * v[t, k] + wK * v[t, k + 1])
                 + wT * ((1.0 - wK) * v[t + 1, k] + wK * v[t + 1, k + 1]))
