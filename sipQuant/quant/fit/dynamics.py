"""Calibration of mean-reverting and stochastic-volatility dynamics."""

import numpy as np

from ._adam import _adam


def fitOU(series, dt=1/252):
    """Calibrate an Ornstein-Uhlenbeck process by exact maximum likelihood.

    The AR(1) representation x[t] = alpha * x[t-1] + beta + eps is estimated by
    ordinary least squares and mapped back to the continuous-time parameters.

    Parameters
    ----------
    series : array-like
        Observed price or spread series (1-D, at least 3 points).
    dt : float
        Time step in years. Default 1/252.

    Returns
    -------
    dict
        ``theta`` (mean-reversion speed), ``mu`` (long-run mean), ``sigma``
        (volatility) and ``logLik``.

    Raises
    ------
    ValueError
        If fewer than 3 observations are supplied.
    """
    x = np.asarray(series, dtype=float).flatten()
    if len(x) < 3:
        raise ValueError("fitOU requires at least 3 observations.")
    xPrev, xCurr = x[:-1], x[1:]
    m = len(xPrev)
    sx, sy = xPrev.sum(), xCurr.sum()
    det = m * (xPrev ** 2).sum() - sx * sx
    if abs(det) < 1e-14:
        alpha, beta = 1.0, 0.0
    else:
        alpha = (m * (xPrev * xCurr).sum() - sx * sy) / det
        beta = (sy - alpha * sx) / m
    sigmaEps2 = float(np.mean((xCurr - alpha * xPrev - beta) ** 2))
    alpha = max(min(alpha, 1.0 - 1e-8), 1e-8) if alpha <= 0.0 or alpha >= 1.0 else alpha
    theta = -np.log(alpha) / dt
    mu = beta / (1.0 - alpha)
    denom = 1.0 - np.exp(-2.0 * theta * dt)
    sigma2 = sigmaEps2 * 2.0 * theta / denom if denom > 1e-12 else sigmaEps2 / dt
    logLik = -0.5 * m * np.log(2.0 * np.pi * sigmaEps2) - 0.5 * m
    return {'theta': float(theta), 'mu': float(mu),
            'sigma': float(np.sqrt(max(sigma2, 0.0))), 'logLik': float(logLik)}


def fitGarch(returns, p=1, q=1, maxIter=200):
    """Calibrate a GARCH(1,1) model by ADAM gradient descent on the Gaussian likelihood.

    Parameters
    ----------
    returns : array-like
        Return series (1-D).
    p, q : int
        GARCH orders. Only (1, 1) is supported; accepted for interface compatibility.
    maxIter : int
        Number of ADAM iterations.

    Returns
    -------
    dict
        ``omega``, ``alpha``, ``beta``, ``logLik``, ``aic`` and ``bic``.

    References
    ----------
    Bollerslev, T. (1986). Generalized autoregressive conditional heteroskedasticity.
    Journal of Econometrics, 31(3), 307-327.
    """
    eps = np.asarray(returns, dtype=float).flatten()
    n = len(eps)

    def negLogLik(params):
        omega, a1, b1 = params
        if omega <= 0 or a1 <= 0 or b1 <= 0 or a1 + b1 >= 0.9999:
            return 1e10
        sigma2 = omega / (1.0 - a1 - b1)
        ll = 0.0
        for t in range(1, n):
            sigma2 = max(omega + a1 * eps[t - 1] ** 2 + b1 * sigma2, 1e-12)
            ll += np.log(sigma2) + eps[t] ** 2 / sigma2
        return 0.5 * ll

    def project(params):
        params = np.maximum(params, [1e-8, 1e-6, 1e-6])
        total = params[1] + params[2]
        if total >= 0.9999:
            params[1:] *= 0.9999 / total
        return params

    params = _adam(negLogLik, [0.0001, 0.1, 0.8], project, maxIter)
    ll = float(-negLogLik(params))
    return {'omega': float(params[0]), 'alpha': float(params[1]), 'beta': float(params[2]),
            'logLik': ll, 'aic': -2 * ll + 6, 'bic': -2 * ll + 3 * np.log(n)}


def fitHeston(prices, dt=1/252, maxIter=300):
    """Calibrate Heston parameters with a discretised Euler likelihood and ADAM.

    Parameters
    ----------
    prices : array-like
        Asset price series (1-D).
    dt : float
        Time step in years. Default 1/252.
    maxIter : int
        Number of ADAM iterations.

    Returns
    -------
    dict
        ``mu``, ``kappa``, ``theta``, ``sigma``, ``rho``, ``v0`` (realised variance
        of the first 21 returns) and ``logLik``.

    References
    ----------
    Heston, S. (1993). A closed-form solution for options with stochastic volatility.
    Review of Financial Studies, 6(2), 327-343.
    """
    logRet = np.diff(np.log(np.asarray(prices, dtype=float).flatten()))

    def negLogLik(params):
        mu, kappa, thetaH, sigmaH, _ = params
        if kappa <= 0 or thetaH <= 0 or sigmaH <= 0:
            return 1e10
        v = thetaH
        ll = 0.0
        for r in logRet:
            v = max(v + kappa * (thetaH - v) * dt, 1e-8)
            varR = v * dt
            ll += 0.5 * (np.log(varR) + (r - (mu - 0.5 * v) * dt) ** 2 / varR)
        return ll

    def project(params):
        params[1:4] = np.maximum(params[1:4], [0.01, 1e-4, 1e-4])
        params[4] = max(min(params[4], 0.999), -0.999)
        return params

    params = _adam(negLogLik, [0.05, 2.0, 0.04, 0.3, -0.5], project, maxIter)
    return {'mu': float(params[0]), 'kappa': float(params[1]), 'theta': float(params[2]),
            'sigma': float(params[3]), 'rho': float(params[4]),
            'v0': float(np.var(logRet[:21]) / dt), 'logLik': float(-negLogLik(params))}
