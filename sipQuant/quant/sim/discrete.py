"""Discrete-time and regime-based path simulators."""

import numpy as np


def arma(arCoefs, maCoefs, sigma, nSteps, nSims, x0=0.0):
    """ARMA(p, q) simulation.

    Parameters
    ----------
    arCoefs : array_like
        AR coefficients (length p).
    maCoefs : array_like
        MA coefficients (length q).
    sigma : float
        Innovation standard deviation.
    nSteps : int
        Number of time steps.
    nSims : int
        Number of simulation paths.
    x0 : float, optional
        Initial value. Default 0.0.

    Returns
    -------
    ndarray, shape (nSims, nSteps)
        Simulated paths.
    """
    p, q = len(arCoefs), len(maCoefs)
    arCoefs = np.asarray(arCoefs)
    maCoefs = np.asarray(maCoefs)
    paths = np.zeros((nSims, nSteps))
    eps = np.random.normal(0, sigma, (nSims, nSteps))
    paths[:, 0] = x0
    for t in range(1, nSteps):
        ar = sum(arCoefs[j] * paths[:, t-j-1] for j in range(min(p, t)))
        ma = sum(maCoefs[j] * eps[:, t-j-1] for j in range(min(q, t)))
        paths[:, t] = ar + ma + eps[:, t]
    return paths


def markovSwitching(mu1, sigma1, mu2, sigma2, p11, p22, nSteps, nSims, x0=0.0):
    """Two-state Markov switching model.

    Parameters
    ----------
    mu1 : float
        Drift in state 0.
    sigma1 : float
        Volatility in state 0.
    mu2 : float
        Drift in state 1.
    sigma2 : float
        Volatility in state 1.
    p11 : float
        Probability of staying in state 0.
    p22 : float
        Probability of staying in state 1.
    nSteps : int
        Number of time steps.
    nSims : int
        Number of simulation paths.
    x0 : float, optional
        Initial value. Default 0.0.

    Returns
    -------
    ndarray, shape (nSims, nSteps)
        Simulated paths.
    """
    paths = np.zeros((nSims, nSteps))
    paths[:, 0] = x0
    states = np.zeros(nSims, dtype=int)
    for t in range(1, nSteps):
        stay = np.random.rand(nSims)
        newStates = np.where(states == 0, stay >= p11, stay < p22).astype(int)
        mu = np.where(newStates == 0, mu1, mu2)
        sig = np.where(newStates == 0, sigma1, sigma2)
        paths[:, t] = paths[:, t-1] + np.random.normal(mu, sig)
        states = newStates
    return paths


def garch(omega, alpha1, beta1, nSteps, nSims):
    """GARCH(1, 1) simulation.

    Parameters
    ----------
    omega : float
        Constant term in variance equation.
    alpha1 : float
        ARCH coefficient.
    beta1 : float
        GARCH coefficient.
    nSteps : int
        Number of time steps.
    nSims : int
        Number of simulation paths.

    Returns
    -------
    ndarray, shape (nSims, nSteps)
        Simulated return paths.
    """
    paths = np.zeros((nSims, nSteps))
    sigma2 = np.full(nSims, omega / max(1 - alpha1 - beta1, 1e-8))
    Z = np.random.randn(nSims, nSteps)
    for t in range(nSteps):
        paths[:, t] = Z[:, t] * np.sqrt(sigma2)
        if t < nSteps - 1:
            sigma2 = omega + alpha1 * paths[:, t]**2 + beta1 * sigma2
    return paths


def compoundPoisson(lambdaRate, jumpMu, jumpSigma, nSteps, nSims, s0=100.0, dt=1/252):
    """Compound Poisson process.

    Parameters
    ----------
    lambdaRate : float
        Poisson arrival rate per unit time.
    jumpMu : float
        Mean jump size.
    jumpSigma : float
        Std dev of jump size.
    nSteps : int
        Number of time steps.
    nSims : int
        Number of simulation paths.
    s0 : float, optional
        Initial level. Default 100.0.
    dt : float, optional
        Time increment. Default 1/252.

    Returns
    -------
    ndarray, shape (nSims, nSteps)
        Simulated paths.
    """
    paths = np.zeros((nSims, nSteps))
    paths[:, 0] = s0
    nJumps = np.random.poisson(lambdaRate * dt, (nSims, nSteps))
    jumpAmts = np.random.normal(jumpMu, jumpSigma, (nSims, nSteps)) * nJumps
    for t in range(1, nSteps):
        paths[:, t] = paths[:, t-1] + jumpAmts[:, t]
    return paths
