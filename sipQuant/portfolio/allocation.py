"""Risk parity, Black-Litterman and minimum CVaR allocation."""

import numpy as np

from ._core import _projSimplex


def riskParity(cov, maxIter=500, tol=1e-8):
    """Equal risk contribution portfolio.

    Minimises 0.5 y'Cy - (1/n) sum log(y) by gradient descent and normalises
    the solution to unit weight sum.

    Parameters
    ----------
    cov : array-like
        (n, n) covariance matrix.
    maxIter : int
        Maximum iterations.
    tol : float
        Convergence tolerance on the step size.

    Returns
    -------
    dict
        weights : (n,) portfolio weights.
        riskContributions : (n,) per-asset contribution to portfolio volatility.

    References
    ----------
    Spinu, F. (2013). An algorithm for computing risk parity weights. SSRN 2297383.
    """
    cov = np.asarray(cov, dtype=float)
    n = cov.shape[0]
    y = np.ones(n)
    lr = 1.0 / (np.max(np.abs(np.diag(cov))) * n + 1e-12)
    for _ in range(maxIter):
        yNew = np.maximum(y - lr * (cov @ y - 1.0 / (n * y)), 1e-10)
        done = np.max(np.abs(yNew - y)) < tol
        y = yNew
        if done:
            break
    x = y / y.sum()
    Cx = cov @ x
    return {'weights': x, 'riskContributions': x * Cx / (np.sqrt(x @ Cx) + 1e-16)}


def blackLitterman(mu, cov, P, Q, Omega=None, tau=0.05, rf=0.0):
    """Black-Litterman posterior returns, covariance and weights.

    Parameters
    ----------
    mu : array-like
        (n,) equilibrium (prior) returns.
    cov : array-like
        (n, n) covariance matrix.
    P : array-like
        (k, n) pick matrix.
    Q : array-like
        (k,) view returns.
    Omega : array-like or None
        (k, k) view uncertainty. If None, the diagonal of P (tau cov) P'.
    tau : float
        Scalar uncertainty of the prior.
    rf : float
        Risk-free rate.

    Returns
    -------
    dict
        muBL : (n,) posterior returns.
        covBL : (n, n) posterior covariance.
        weights : (n,) unconstrained mean-variance weights summing to one.

    References
    ----------
    Black, F. and Litterman, R. (1992). Global portfolio optimization.
    Financial Analysts Journal, 48(5).
    """
    mu = np.asarray(mu, dtype=float)
    cov = np.asarray(cov, dtype=float)
    P = np.asarray(P, dtype=float)
    Q = np.asarray(Q, dtype=float)
    priorCov = tau * cov
    if Omega is None:
        Omega = np.diag(np.diag(P @ priorCov @ P.T))
    M = priorCov @ P.T @ np.linalg.inv(P @ priorCov @ P.T + Omega)
    muBL = mu + M @ (Q - P @ mu)
    covBL = (1.0 + tau) * cov - M @ P @ priorCov
    w = np.linalg.inv(covBL + np.eye(len(mu)) * 1e-10) @ (muBL - rf)
    if abs(w.sum()) > 1e-12:
        w /= w.sum()
    return {'muBL': muBL, 'covBL': covBL, 'weights': w}


def minCvar(returns, alpha=0.05, maxIter=500):
    """Minimum CVaR long-only portfolio by projected subgradient descent.

    Parameters
    ----------
    returns : array-like
        (T, n) return matrix.
    alpha : float
        Significance level (0.05 for 95% CVaR).
    maxIter : int
        Maximum iterations.

    Returns
    -------
    dict
        weights : (n,) portfolio weights.
        cvar : expected shortfall of the portfolio, positive for a loss.
        var : value at risk of the portfolio, positive for a loss.

    References
    ----------
    Rockafellar, R. T. and Uryasev, S. (2000). Optimization of conditional
    value-at-risk. Journal of Risk, 2(3).
    """
    returns = np.asarray(returns, dtype=float)
    T, n = returns.shape
    nTail = max(1, int(np.ceil(alpha * T)))
    w = np.ones(n) / n
    velocity = np.zeros(n)
    for _ in range(maxIter):
        tailIdx = np.argsort(-(returns @ w))[::-1][:nTail]
        velocity = 0.9 * velocity - 1e-3 * returns[tailIdx].mean(axis=0)
        wNew = _projSimplex(w - velocity)
        done = np.max(np.abs(wNew - w)) < 1e-9
        w = wNew
        if done:
            break
    losses = np.sort(-(returns @ w))[::-1]
    return {'weights': w, 'cvar': float(losses[:nTail].mean()), 'var': float(losses[nTail - 1])}
