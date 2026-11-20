"""CAPM regression and rolling beta."""

import numpy as np

from ..econometrics._core import _betaInc


def _pValue(tStat, df):
    """Two-tailed Student-t p-value via the regularised incomplete beta function."""
    if df <= 0:
        return np.nan
    return float(np.clip(_betaInc(df / 2.0, 0.5, df / (df + float(tStat) ** 2)), 0.0, 1.0))


def capm(assetReturns, marketReturns, rf=0.0):
    """CAPM regression: excess asset return = alpha + beta * excess market return.

    Parameters
    ----------
    assetReturns : array-like
        Length n.
    marketReturns : array-like
        Length n.
    rf : float
        Risk-free rate (scalar, same units as returns).

    Returns
    -------
    dict with keys:
        alpha       : intercept.
        beta        : market slope.
        rSquared    : coefficient of determination.
        tStatAlpha  : t-statistic of alpha.
        tStatBeta   : t-statistic of beta.
        pValueAlpha : two-tailed p-value of alpha.
        pValueBeta  : two-tailed p-value of beta.

    References
    ----------
    Sharpe (1964), Capital Asset Prices, Journal of Finance 19(3).
    """
    y = np.asarray(assetReturns, dtype=float) - rf
    x = np.asarray(marketReturns, dtype=float) - rf
    n = len(y)

    X = np.column_stack([np.ones(n), x])
    coef = np.linalg.lstsq(X, y, rcond=None)[0]
    alpha, beta = float(coef[0]), float(coef[1])

    ssTot = float(np.sum((y - np.mean(y)) ** 2))
    ssRes = float(np.sum((y - X @ coef) ** 2))
    rSquared = 1.0 - ssRes / ssTot if ssTot > 0 else 0.0

    df = n - 2
    s2 = ssRes / df if df > 0 else np.nan
    XtXinv = np.linalg.pinv(X.T @ X)
    seAlpha = float(np.sqrt(s2 * XtXinv[0, 0]))
    seBeta = float(np.sqrt(s2 * XtXinv[1, 1]))

    tStatAlpha = alpha / seAlpha if seAlpha > 0 else np.nan
    tStatBeta = beta / seBeta if seBeta > 0 else np.nan

    return {
        'alpha': alpha,
        'beta': beta,
        'rSquared': float(rSquared),
        'tStatAlpha': float(tStatAlpha),
        'tStatBeta': float(tStatBeta),
        'pValueAlpha': _pValue(tStatAlpha, df),
        'pValueBeta': _pValue(tStatBeta, df),
    }


def rollingBeta(assetReturns, marketReturns, window=60, rf=0.0):
    """Rolling CAPM beta over a sliding window.

    Parameters
    ----------
    assetReturns : array-like
        Length n.
    marketReturns : array-like
        Length n.
    window : int
        Rolling window length.
    rf : float
        Risk-free rate.

    Returns
    -------
    dict with keys:
        betas    : array of length n - window + 1.
        alphas   : array of length n - window + 1.
        rSquared : array of length n - window + 1.
    """
    assetReturns = np.asarray(assetReturns, dtype=float)
    marketReturns = np.asarray(marketReturns, dtype=float)
    window = int(window)

    fits = [capm(assetReturns[i:i + window], marketReturns[i:i + window], rf=rf)
            for i in range(len(assetReturns) - window + 1)]

    return {
        'betas': np.array([f['beta'] for f in fits]),
        'alphas': np.array([f['alpha'] for f in fits]),
        'rSquared': np.array([f['rSquared'] for f in fits]),
    }
