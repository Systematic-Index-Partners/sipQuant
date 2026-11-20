"""Structural break tests and forecast comparison."""

from itertools import combinations

import numpy as np

from ._core import _chiSqCdf, _design, _tCdf
from .regression import ols

__all__ = ['chowTest', 'baiPerron', 'cusum', 'dieboldMariano']


def chowTest(y, X, breakPoint, addConst=True):
    """
    Chow test for a structural break at a known date.

    The sample is split at ``breakPoint`` and pooled OLS is compared with
    the two separate regressions.

    Parameters
    ----------
    y : array_like
        Dependent variable (1-D, length n).
    X : array_like
        Independent variables.
    breakPoint : int
        Index splitting the sample into ``[0:breakPoint]`` and ``[breakPoint:]``.
    addConst : bool, optional
        Add a constant term. Default True.

    Returns
    -------
    dict
        fStat, pValue, conclusion.

    References
    ----------
    Chow, G. (1960). Tests of equality between sets of coefficients in two
    linear regressions.
    """
    y = np.asarray(y, dtype=float).flatten()
    X = _design(X)
    n = len(y)
    k = X.shape[1] + int(addConst)

    try:
        ssrPooled = ols(y, X, addConst=addConst)['sse']
        ssrSplit = (ols(y[:breakPoint], X[:breakPoint], addConst=addConst)['sse']
                    + ols(y[breakPoint:], X[breakPoint:], addConst=addConst)['sse'])
    except np.linalg.LinAlgError:
        return {'fStat': np.nan, 'pValue': np.nan,
                'conclusion': 'Fail to reject H0 (singular matrix)'}

    dfDenom = n - 2 * k
    if dfDenom <= 0 or ssrSplit <= 0:
        fStat = pValue = np.nan
    else:
        fStat = ((ssrPooled - ssrSplit) / k) / (ssrSplit / dfDenom)
        pValue = 1 - _chiSqCdf(fStat * k, k)

    reject = not np.isnan(pValue) and pValue < 0.05
    return {
        'fStat': fStat,
        'pValue': pValue,
        'conclusion': "Reject H0: structural break detected" if reject else "Fail to reject H0",
    }


def baiPerron(y, X, maxBreaks=3, addConst=True):
    """
    Bai-Perron multiple structural break search.

    For each break count ``b = 1 .. maxBreaks`` all break configurations with
    segments of at least ``max(15, n // 10)`` observations are evaluated and
    the one minimising total SSR is kept.

    Parameters
    ----------
    y : array_like
        Dependent variable (1-D).
    X : array_like
        Independent variables.
    maxBreaks : int, optional
        Maximum number of breaks considered. Default 3.
    addConst : bool, optional
        Add a constant term. Default True.

    Returns
    -------
    dict
        nBreaks, breakIndices, ssrByBreaks.

    References
    ----------
    Bai, J. and Perron, P. (1998). Estimating and testing linear models with
    multiple structural changes.
    """
    y = np.asarray(y, dtype=float).flatten()
    X = _design(X)
    n = len(y)
    minSeg = max(15, n // 10)

    def segSsr(start, end):
        if end - start < 2:
            return np.sum((y[start:end] - np.mean(y[start:end]))**2) if end > start else 0.0
        return ols(y[start:end], X[start:end], addConst=addConst)['sse']

    ssrNoBreak = segSsr(0, n)
    ssrByBreaks = {}
    bestBreaks = 0
    bestIndices = []
    bestSsr = ssrNoBreak
    candidates = range(minSeg, n - minSeg)

    for b in range(1, maxBreaks + 1):
        if len(candidates) < b:
            continue
        bestSsrB = np.inf
        bestIdxB = None
        for pts in combinations(candidates, b):
            edges = [0, *pts, n]
            if any(edges[i + 1] - edges[i] < minSeg for i in range(len(edges) - 1)):
                continue
            totalSsr = sum(segSsr(edges[i], edges[i + 1]) for i in range(len(edges) - 1))
            if totalSsr < bestSsrB:
                bestSsrB = totalSsr
                bestIdxB = list(pts)
        if bestIdxB is not None:
            ssrByBreaks[b] = bestSsrB
            if bestSsrB < bestSsr:
                bestSsr, bestBreaks, bestIndices = bestSsrB, b, bestIdxB

    ssrByBreaks[0] = ssrNoBreak
    return {
        'nBreaks': bestBreaks,
        'breakIndices': bestIndices,
        'ssrByBreaks': ssrByBreaks,
    }


def cusum(y, X, addConst=True):
    """
    CUSUM test for parameter stability based on recursive residuals.

    Standardised one-step-ahead prediction errors from an expanding OLS are
    cumulated and compared with the Brown-Durbin-Evans boundary.

    Parameters
    ----------
    y : array_like
        Dependent variable (1-D).
    X : array_like
        Independent variables.
    addConst : bool, optional
        Add a constant term. Default True.

    Returns
    -------
    dict
        cusumStat (ndarray), critBands (dict with 'upper' and 'lower'),
        conclusion.

    References
    ----------
    Brown, R., Durbin, J. and Evans, J. (1975). Techniques for testing the
    constancy of regression relationships over time.
    """
    y = np.asarray(y, dtype=float).flatten()
    X = _design(X, addConst)
    n, k = X.shape

    recResid = []
    for t in range(k + 1, n + 1):
        Xt = X[:t - 1]
        yt = y[:t - 1]
        beta = np.linalg.lstsq(Xt, yt, rcond=None)[0]
        xNew = X[t - 1]
        sigmaHat2 = np.sum((yt - Xt @ beta)**2) / max(t - 1 - k, 1)
        fVar = sigmaHat2 * (1 + xNew @ np.linalg.pinv(Xt.T @ Xt) @ xNew)
        recResid.append((y[t - 1] - xNew @ beta) / np.sqrt(max(fVar, 1e-12)))

    recResid = np.array(recResid)
    m = len(recResid)
    sigma = np.std(recResid, ddof=1) if m > 1 else 1.0
    cusumStat = np.cumsum(recResid) / (sigma * np.sqrt(m))
    upper = 0.948 * (1 + 2 * np.arange(1, m + 1) / m)

    return {
        'cusumStat': cusumStat,
        'critBands': {'upper': upper, 'lower': -upper},
        'conclusion': ("Reject H0: structural change detected"
                       if np.max(np.abs(cusumStat)) > 0.948 else "Fail to reject H0"),
    }


def dieboldMariano(e1, e2, h=1, power=2):
    """
    Diebold-Mariano test of equal predictive accuracy.

    The loss differential is ``|e1|^power - |e2|^power``. The long-run
    variance uses Bartlett weights with ``h - 1`` lags, the
    Harvey-Leybourne-Newbold small-sample correction is applied and the
    statistic is referred to a Student t distribution with ``n - 1`` degrees
    of freedom.

    Parameters
    ----------
    e1, e2 : array_like
        Forecast errors of the two competing forecasts.
    h : int, optional
        Forecast horizon. Default 1.
    power : float, optional
        Loss exponent (2 squared error, 1 absolute error). Default 2.

    Returns
    -------
    dict
        testStatistic, pValue, conclusion.

    References
    ----------
    Diebold, F. and Mariano, R. (1995). Comparing predictive accuracy.
    Harvey, D., Leybourne, S. and Newbold, P. (1997). Testing the equality of
    prediction mean squared errors.
    """
    d = np.abs(np.asarray(e1, dtype=float))**power - np.abs(np.asarray(e2, dtype=float))**power
    n = len(d)
    centered = d - d.mean()
    lrv = centered @ centered / n
    for k in range(1, h):
        lrv += 2 * (1 - k / h) * (centered[k:] @ centered[:-k]) / n

    if lrv <= 0:
        stat, pValue = 0.0, 1.0
    else:
        stat = d.mean() / np.sqrt(lrv / n) * np.sqrt((n + 1 - 2 * h + h * (h - 1) / n) / n)
        pValue = 2 * (1 - _tCdf(abs(stat), n - 1))

    return {
        'testStatistic': float(stat),
        'pValue': float(pValue),
        'conclusion': "Reject H0: unequal accuracy" if pValue < 0.05 else "Fail to reject H0",
    }
