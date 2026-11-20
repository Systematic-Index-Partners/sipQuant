"""Copula samplers."""

import numpy as np

from ..._math import normCdf


def _correlation(rho, d):
    """Positive-definite correlation matrix from a scalar or full matrix."""
    rho = np.asarray(rho, dtype=float)
    corr = rho * np.ones((d, d)) + (1.0 - rho) * np.eye(d) if rho.ndim == 0 else rho.copy()
    vals, vecs = np.linalg.eigh(corr)
    corr = (vecs * np.maximum(vals, 1e-8)) @ vecs.T
    scale = 1.0 / np.sqrt(np.diag(corr))
    return corr * np.outer(scale, scale)


def _tCdfApprox(t, df):
    """Normal-based approximation to the Student-t distribution function."""
    return normCdf(t * (1.0 - 1.0 / (4.0 * df)) / np.sqrt(1.0 + t * t / (2.0 * df)))


def gaussianCopula(n, rho, d=2, seed=None):
    """Sample from a Gaussian copula.

    Parameters
    ----------
    n : int
        Number of samples.
    rho : float or array-like
        Scalar equicorrelation or a (d x d) correlation matrix.
    d : int
        Dimension.
    seed : int or None
        Seed for the random generator.

    Returns
    -------
    ndarray
        (n x d) array of uniform marginals in [0, 1].
    """
    rng = np.random.default_rng(seed)
    L = np.linalg.cholesky(_correlation(rho, d))
    return np.clip(normCdf(rng.standard_normal((n, d)) @ L.T), 0.0, 1.0)


def tCopula(n, rho, df, d=2, seed=None):
    """Sample from a Student-t copula.

    Parameters
    ----------
    n : int
        Number of samples.
    rho : float or array-like
        Scalar equicorrelation or a (d x d) correlation matrix.
    df : float
        Degrees of freedom.
    d : int
        Dimension.
    seed : int or None
        Seed for the random generator.

    Returns
    -------
    ndarray
        (n x d) array of uniform marginals in [0, 1].
    """
    rng = np.random.default_rng(seed)
    L = np.linalg.cholesky(_correlation(rho, d))
    x = rng.standard_normal((n, d)) @ L.T
    t = x / np.sqrt(rng.chisquare(df, size=n)[:, None] / df)
    return np.clip(_tCdfApprox(t, df), 0.0, 1.0)


def claytonCopula(n, theta, seed=None):
    """Sample a bivariate Clayton copula by conditional sampling.

    The copula is C(u, v) = (u^-theta + v^-theta - 1)^(-1/theta).

    Parameters
    ----------
    n : int
        Number of samples.
    theta : float
        Dependence parameter, floored at 1e-6.
    seed : int or None
        Seed for the random generator.

    Returns
    -------
    ndarray
        (n x 2) array of uniform marginals.
    """
    rng = np.random.default_rng(seed)
    theta = max(float(theta), 1e-6)
    u = rng.uniform(0, 1, n)
    p = rng.uniform(0, 1, n)
    v = (p ** (-theta / (1.0 + theta)) + u ** (-theta) - 1.0) ** (-1.0 / theta)
    return np.column_stack([np.clip(u, 1e-10, 1.0 - 1e-10), np.clip(v, 1e-10, 1.0 - 1e-10)])


def gumbelCopula(n, theta, seed=None):
    """Sample a bivariate Gumbel copula with the Marshall-Olkin algorithm.

    The positive stable mixing variable is drawn with the Chambers-Mallows-Stuck
    method. For theta = 1 the samples are independent uniforms.

    Parameters
    ----------
    n : int
        Number of samples.
    theta : float
        Dependence parameter, floored at 1.
    seed : int or None
        Seed for the random generator.

    Returns
    -------
    ndarray
        (n x 2) array of uniform marginals.
    """
    rng = np.random.default_rng(seed)
    alpha = 1.0 / max(float(theta), 1.0)
    if abs(alpha - 1.0) < 1e-6:
        return rng.uniform(0, 1, (n, 2))
    phi = (rng.uniform(0, 1, n) - 0.5) * np.pi
    w = rng.exponential(1.0, n)
    stable = (np.sin(alpha * phi) / (np.cos(phi) + 1e-16) ** (1.0 / alpha)) * \
             ((np.cos((1.0 - alpha) * phi) / (w + 1e-16)) ** ((1.0 - alpha) / alpha))
    stable = np.abs(stable) + 1e-10
    e = rng.exponential(1.0, (n, 2))
    return np.clip(np.exp(-(e / stable[:, None]) ** alpha), 1e-10, 1.0 - 1e-10)
