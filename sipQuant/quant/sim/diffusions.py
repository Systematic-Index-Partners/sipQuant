"""Continuous-state diffusion and jump-diffusion path simulators."""

import numpy as np


def gbm(mu, sigma, nSteps, nSims, s0=1.0, dt=1/252):
    """Geometric Brownian Motion.

    Parameters
    ----------
    mu : float
        Drift.
    sigma : float
        Volatility.
    nSteps : int
        Number of time steps.
    nSims : int
        Number of simulation paths.
    s0 : float, optional
        Initial price. Default 1.0.
    dt : float, optional
        Time increment. Default 1/252.

    Returns
    -------
    ndarray, shape (nSims, nSteps)
        Simulated price paths.
    """
    Z = np.random.randn(nSims, nSteps)
    inc = (mu - 0.5 * sigma**2) * dt + sigma * np.sqrt(dt) * Z
    return s0 * np.exp(np.cumsum(inc, axis=1))


def ou(theta, mu, sigma, nSteps, nSims, x0=0.0, dt=1/252):
    """Ornstein-Uhlenbeck process.

    Parameters
    ----------
    theta : float
        Mean-reversion speed.
    mu : float
        Long-run mean.
    sigma : float
        Volatility.
    nSteps : int
        Number of time steps.
    nSims : int
        Number of simulation paths.
    x0 : float, optional
        Initial value. Default 0.0.
    dt : float, optional
        Time increment. Default 1/252.

    Returns
    -------
    ndarray, shape (nSims, nSteps)
        Simulated paths.
    """
    paths = np.zeros((nSims, nSteps))
    paths[:, 0] = x0
    Z = np.random.randn(nSims, nSteps)
    for t in range(1, nSteps):
        paths[:, t] = (paths[:, t-1]
                       + theta * (mu - paths[:, t-1]) * dt
                       + sigma * np.sqrt(dt) * Z[:, t])
    return paths


def levyOu(theta, mu, sigma, jumpLambda, jumpMu, jumpSigma,
           nSteps, nSims, x0=0.0, dt=1/252):
    """Levy-driven Ornstein-Uhlenbeck process with compound Poisson jumps.

    Parameters
    ----------
    theta : float
        Mean-reversion speed.
    mu : float
        Long-run mean.
    sigma : float
        Diffusion volatility.
    jumpLambda : float
        Poisson jump arrival rate.
    jumpMu : float
        Mean jump size.
    jumpSigma : float
        Std dev of jump size.
    nSteps : int
        Number of time steps.
    nSims : int
        Number of simulation paths.
    x0 : float, optional
        Initial value. Default 0.0.
    dt : float, optional
        Time increment. Default 1/252.

    Returns
    -------
    ndarray, shape (nSims, nSteps)
        Simulated paths.
    """
    paths = np.zeros((nSims, nSteps))
    paths[:, 0] = x0
    Z = np.random.randn(nSims, nSteps)
    nJumps = np.random.poisson(jumpLambda * dt, (nSims, nSteps))
    jumpSizes = np.random.normal(jumpMu, jumpSigma, (nSims, nSteps)) * (nJumps > 0)
    for t in range(1, nSteps):
        paths[:, t] = (paths[:, t-1]
                       + theta * (mu - paths[:, t-1]) * dt
                       + sigma * np.sqrt(dt) * Z[:, t]
                       + jumpSizes[:, t])
    return paths


def heston(mu, kappa, theta, sigma, rho, s0=100.0, v0=0.04,
           nSteps=252, nSims=1000, dt=1/252):
    """Heston stochastic volatility model.

    Parameters
    ----------
    mu : float
        Drift of the underlying asset.
    kappa : float
        Mean-reversion speed of variance.
    theta : float
        Long-run variance.
    sigma : float
        Volatility of variance (vol-of-vol).
    rho : float
        Correlation between asset and variance Brownian motions.
    s0 : float, optional
        Initial asset price. Default 100.0.
    v0 : float, optional
        Initial variance. Default 0.04.
    nSteps : int, optional
        Number of time steps. Default 252.
    nSims : int, optional
        Number of simulation paths. Default 1000.
    dt : float, optional
        Time increment. Default 1/252.

    Returns
    -------
    dict
        prices : ndarray, shape (nSims, nSteps)
        variances : ndarray, shape (nSims, nSteps)
    """
    prices = np.zeros((nSims, nSteps))
    variances = np.zeros((nSims, nSteps))
    prices[:, 0] = s0
    variances[:, 0] = v0
    Z1 = np.random.randn(nSims, nSteps)
    Z2 = rho * Z1 + np.sqrt(1 - rho**2) * np.random.randn(nSims, nSteps)
    for t in range(1, nSteps):
        vt = np.maximum(variances[:, t-1], 0)
        variances[:, t] = np.maximum(
            vt + kappa * (theta - vt) * dt + sigma * np.sqrt(vt * dt) * Z2[:, t], 0)
        prices[:, t] = prices[:, t-1] * np.exp(
            (mu - 0.5 * vt) * dt + np.sqrt(vt * dt) * Z1[:, t])
    return {'prices': prices, 'variances': variances}
