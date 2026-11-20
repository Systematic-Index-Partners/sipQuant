"""Copula calibration."""

import numpy as np

from ..._math import normCdf, normPpf
from ..distributions import kendallTau


def fitCopula(data, copulaType='gaussian'):
    """Fit a bivariate copula to data.

    Marginals are mapped to uniforms by the rank-based probability integral
    transform. The Gaussian and t copulas estimate the correlation from normal
    scores; Clayton and Gumbel invert Kendall's tau.

    Parameters
    ----------
    data : array-like
        (n x d) data matrix; only the first two columns enter the estimate.
    copulaType : {'gaussian', 't', 'clayton', 'gumbel'}
        Copula family.

    Returns
    -------
    dict
        ``param`` (dict with ``rho`` and, for t, ``df``; a scalar ``theta`` for
        Clayton and Gumbel), ``logLik`` (computed for the Gaussian copula only,
        otherwise 0) and ``tailDep`` (dict with ``lower`` and ``upper``).

    Raises
    ------
    ValueError
        If ``copulaType`` is not one of the supported families.
    """
    data = np.asarray(data, dtype=float)
    n = data.shape[0]
    u = (np.argsort(np.argsort(data, axis=0), axis=0) + 1) / (n + 1.0)

    if copulaType in ('gaussian', 't'):
        z = normPpf(u)
        rho = max(min(float(np.corrcoef(z[:, 0], z[:, 1])[0, 1]), 0.9999), -0.9999)
        if copulaType == 'gaussian':
            R = np.array([[1.0, rho], [rho, 1.0]])
            quad = np.einsum('ij,jk,ik->i', z, np.linalg.inv(R), z) - np.sum(z * z, axis=1)
            logLik = float(-0.5 * n * np.log(np.linalg.det(R)) - 0.5 * quad.sum())
            return {'param': {'rho': rho}, 'logLik': logLik,
                    'tailDep': {'lower': 0.0, 'upper': 0.0}}
        tau = kendallTau(u[:, 0], u[:, 1])
        df = max(2.1, min(2.0 / (1.0 - abs(tau)) if abs(tau) < 1.0 else 30.0, 30.0))
        tail = 2.0 * float(normCdf(-np.sqrt((df + 1) * (1 - rho) / (1 + rho))))
        return {'param': {'rho': rho, 'df': df}, 'logLik': 0.0,
                'tailDep': {'lower': tail, 'upper': tail}}

    if copulaType == 'clayton':
        tau = max(kendallTau(u[:, 0], u[:, 1]), 0.01)
        theta = max(2.0 * tau / (1.0 - tau), 0.01)
        return {'param': theta, 'logLik': 0.0,
                'tailDep': {'lower': 2.0 ** (-1.0 / theta), 'upper': 0.0}}

    if copulaType == 'gumbel':
        tau = max(kendallTau(u[:, 0], u[:, 1]), 0.01)
        theta = max(1.0 / (1.0 - tau), 1.0)
        return {'param': theta, 'logLik': 0.0,
                'tailDep': {'lower': 0.0, 'upper': 2.0 - 2.0 ** (1.0 / theta)}}

    raise ValueError(f"copulaType must be 'gaussian', 't', 'clayton', or 'gumbel'. Got '{copulaType}'.")
