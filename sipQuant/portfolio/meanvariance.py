"""Mean-variance optimisation, efficient frontier and maximum Sharpe portfolios."""

import numpy as np

from ._core import _projSimplex


def meanVariance(mu, cov, targetReturn=None, allowShort=False):
    """Mean-variance optimisation.

    Parameters
    ----------
    mu : array-like
        (n,) expected returns.
    cov : array-like
        (n, n) covariance matrix.
    targetReturn : float or None
        Required portfolio return. If None, the global minimum-variance portfolio.
    allowShort : bool
        If True, the analytical Lagrange solution with weights summing to one.
        If False, momentum gradient descent projected onto the simplex.

    Returns
    -------
    dict
        weights : (n,) portfolio weights.
        return : expected portfolio return.
        volatility : portfolio standard deviation.
        sharpe : return over volatility.
    """
    mu = np.asarray(mu, dtype=float)
    cov = np.asarray(cov, dtype=float)
    n = len(mu)

    if allowShort:
        covInv = np.linalg.inv(cov)
        ones = np.ones(n)
        A = float(ones @ covInv @ ones)
        B = float(ones @ covInv @ mu)
        C = float(mu @ covInv @ mu)
        D = A * C - B * B
        if targetReturn is None:
            w = covInv @ ones / A
        else:
            w = covInv @ ((C - B * targetReturn) / D * ones + (A * targetReturn - B) / D * mu)
    else:
        w = np.ones(n) / n
        velocity = np.zeros(n)
        for _ in range(5000):
            grad = 2.0 * cov @ w
            if targetReturn is not None:
                grad -= 200.0 * (w @ mu - targetReturn) * mu
            velocity = 0.9 * velocity + 2e-3 * grad
            wNew = _projSimplex(w - velocity)
            done = np.max(np.abs(wNew - w)) < 1e-9
            w = wNew
            if done:
                break

    ret = float(w @ mu)
    vol = float(np.sqrt(w @ cov @ w))
    return {'weights': w, 'return': ret, 'volatility': vol, 'sharpe': ret / vol if vol > 1e-12 else 0.0}


def efficientFrontier(mu, cov, nPoints=50, allowShort=False):
    """Trace the efficient frontier from the minimum-variance return to the highest asset return.

    Parameters
    ----------
    mu : array-like
        (n,) expected returns.
    cov : array-like
        (n, n) covariance matrix.
    nPoints : int
        Number of frontier points.
    allowShort : bool
        Allow short positions.

    Returns
    -------
    dict
        returns : (nPoints,) portfolio returns.
        volatilities : (nPoints,) portfolio volatilities.
        weights : (nPoints, n) portfolio weights.
    """
    mu = np.asarray(mu, dtype=float)
    cov = np.asarray(cov, dtype=float)
    rMin = meanVariance(mu, cov, allowShort=allowShort)['return']
    results = [meanVariance(mu, cov, float(t), allowShort) for t in np.linspace(rMin, mu.max(), nPoints)]
    return {
        'returns': np.array([r['return'] for r in results]),
        'volatilities': np.array([r['volatility'] for r in results]),
        'weights': np.array([r['weights'] for r in results]),
    }


def maxSharpe(mu, cov, rf=0.0, allowShort=False):
    """Maximum Sharpe ratio portfolio.

    Parameters
    ----------
    mu : array-like
        (n,) expected returns.
    cov : array-like
        (n, n) covariance matrix.
    rf : float
        Risk-free rate.
    allowShort : bool
        If True, the analytical tangency portfolio. If False, projected
        gradient ascent on the simplex.

    Returns
    -------
    dict
        weights : (n,) portfolio weights.
        sharpe : excess return over volatility.
        return : expected portfolio return.
        volatility : portfolio standard deviation.
    """
    mu = np.asarray(mu, dtype=float)
    cov = np.asarray(cov, dtype=float)
    n = len(mu)
    excess = mu - rf

    if allowShort:
        w = np.linalg.inv(cov + np.eye(n) * 1e-10) @ excess
        if abs(w.sum()) > 1e-12:
            w /= w.sum()
    else:
        w = np.ones(n) / n
        velocity = np.zeros(n)
        for _ in range(8000):
            portRet = float(w @ excess)
            portVar = float(w @ cov @ w)
            portVol = np.sqrt(max(portVar, 1e-16))
            grad = (excess * portVol - portRet * (cov @ w) / portVol) / (portVar + 1e-16)
            velocity = 0.9 * velocity + 1e-3 * grad
            wNew = _projSimplex(w + velocity)
            done = np.max(np.abs(wNew - w)) < 1e-9
            w = wNew
            if done:
                break

    ret = float(w @ mu)
    vol = float(np.sqrt(w @ cov @ w))
    return {'weights': w, 'sharpe': (ret - rf) / vol if vol > 1e-12 else 0.0, 'return': ret, 'volatility': vol}
