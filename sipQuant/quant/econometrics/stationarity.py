"""Unit root, stationarity and Granger causality tests."""

import numpy as np

from ._core import _chiSqCdf
from .regression import ols

__all__ = ['adfTest', 'kpssTest', 'grangerCausality']

_ADF_CRITICAL = {
    'nc': {'1%': -2.58, '5%': -1.95, '10%': -1.62},
    'c': {'1%': -3.43, '5%': -2.86, '10%': -2.57},
    'ct': {'1%': -3.96, '5%': -3.41, '10%': -3.13},
}
_KPSS_CRITICAL = {
    'c': {'1%': 0.739, '5%': 0.463, '10%': 0.347},
    'ct': {'1%': 0.216, '5%': 0.146, '10%': 0.119},
}


def _defaultLags(n):
    """Schwert rule of thumb for the maximum lag order."""
    return int(np.ceil(12 * (n / 100)**(1 / 4)))


def adfTest(series, lags=None, regression='c', autolag='AIC'):
    """
    Augmented Dickey-Fuller test for a unit root.

    Critical values are the asymptotic MacKinnon values; ``pValue`` is a
    fixed placeholder of 0.05 and the conclusion is based on the 5 percent
    critical value.

    Parameters
    ----------
    series : array_like
        Time series to test.
    lags : int, optional
        Number of lagged differences. Chosen via ``autolag`` if None.
    regression : str, optional
        'nc' no constant, 'c' constant, 'ct' constant and trend. Default 'c'.
    autolag : str, optional
        Information criterion for lag selection, 'AIC' or 'BIC'. Default 'AIC'.

    Returns
    -------
    dict
        testStatistic, pValue, criticalValues, conclusion, optimalLag.

    References
    ----------
    Dickey, D. and Fuller, W. (1979). Distribution of the estimators for
    autoregressive time series with a unit root.
    """
    series = np.asarray(series)
    n = len(series)
    maxLags = _defaultLags(n) if lags is None else lags
    dy = np.diff(series)

    def fit(p):
        cols = {'nc': [], 'c': [np.ones(n - 1)], 'ct': [np.ones(n - 1), np.arange(1, n)]}[regression]
        cols.append(series[:-1])
        for i in range(1, p + 1):
            lag = np.zeros(n - 1)
            lag[i:] = dy[:-i]
            cols.append(lag)
        X = np.column_stack(cols)
        model = ols(dy, X, addConst=False)
        ssr = np.sum(model['residuals']**2)
        penalty = 2 if autolag == 'AIC' else np.log(n - 1)
        return np.log(ssr / (n - 1)) + penalty * X.shape[1] / (n - 1), model

    if lags is None and autolag is not None:
        fits = {p: fit(p) for p in range(maxLags + 1)}
        optimalLag = min(fits, key=lambda p: fits[p][0])
        model = fits[optimalLag][1]
    else:
        optimalLag = maxLags
        model = fit(maxLags)[1]

    adfStat = model['tStats'][{'nc': 0, 'c': 1, 'ct': 2}[regression]]
    critVals = _ADF_CRITICAL[regression]

    return {
        'testStatistic': adfStat,
        'pValue': 0.05,
        'criticalValues': critVals,
        'conclusion': "Reject H0: unit root" if adfStat < critVals['5%'] else "Fail to reject H0",
        'optimalLag': optimalLag,
    }


def kpssTest(series, lags=None, regression='c'):
    """
    KPSS test for stationarity.

    The long-run variance uses Bartlett weights. ``pValue`` is a fixed
    placeholder of 0.05 and the conclusion is based on the 5 percent critical
    value.

    Parameters
    ----------
    series : array_like
        Time series to test.
    lags : int, optional
        Bandwidth for the long-run variance. Defaults to the Schwert rule.
    regression : str, optional
        'c' constant or 'ct' constant and trend. Default 'c'.

    Returns
    -------
    dict
        testStatistic, pValue, criticalValues, conclusion, lags.

    References
    ----------
    Kwiatkowski, D., Phillips, P., Schmidt, P. and Shin, Y. (1992). Testing
    the null hypothesis of stationarity against the alternative of a unit root.
    """
    series = np.asarray(series)
    n = len(series)
    if lags is None:
        lags = _defaultLags(n)

    if regression == 'c':
        resid = series - np.mean(series)
    else:
        X = np.column_stack([np.ones(n), np.arange(1, n + 1)])
        resid = series - X @ np.linalg.lstsq(X, series, rcond=None)[0]

    autoCov = np.array([np.sum(resid[l:] * resid[:len(resid) - l]) for l in range(lags + 1)]) / n
    weights = 1 - np.arange(1, lags + 1) / (lags + 1)
    s2 = autoCov[0] + 2 * np.sum(weights * autoCov[1:])
    kpssStat = np.sum(np.cumsum(resid)**2) / (n**2 * s2)

    critVals = _KPSS_CRITICAL['c' if regression == 'c' else 'ct']

    return {
        'testStatistic': kpssStat,
        'pValue': 0.05,
        'criticalValues': critVals,
        'conclusion': "Reject H0: stationarity" if kpssStat > critVals['5%'] else "Fail to reject H0",
        'lags': lags,
    }


def grangerCausality(y, x, maxLag=4):
    """
    Granger causality test of whether ``x`` helps predict ``y``.

    For each lag order the restricted autoregression of ``y`` is compared
    with the regression augmented by lags of ``x``.

    Parameters
    ----------
    y : array_like
        Dependent time series.
    x : array_like
        Candidate causal time series.
    maxLag : int, optional
        Maximum lag order tested. Default 4.

    Returns
    -------
    dict
        lags, fStats, pValues, conclusion.

    References
    ----------
    Granger, C. (1969). Investigating causal relations by econometric models
    and cross-spectral methods.
    """
    y = np.asarray(y)
    x = np.asarray(x)
    n = len(y)
    fStats = []
    pValues = []

    for lag in range(1, maxLag + 1):
        yLagged = [y[lag - i:n - i] for i in range(1, lag + 1)]
        xLagged = [x[lag - i:n - i] for i in range(1, lag + 1)]
        yTrain = y[lag:]

        rss1 = ols(yTrain, np.column_stack(yLagged), addConst=True)['sse']
        rss2 = ols(yTrain, np.column_stack(yLagged + xLagged), addConst=True)['sse']
        dfDenom = n - 3 * lag - 1

        if dfDenom > 0 and rss2 > 0:
            fStat = ((rss1 - rss2) / lag) / (rss2 / dfDenom)
            pValue = 1 - _chiSqCdf(fStat * lag, lag)
        else:
            fStat = pValue = np.nan

        fStats.append(fStat)
        pValues.append(pValue)

    minPValue = np.nanmin(pValues) if pValues else 1.0
    return {
        'lags': list(range(1, maxLag + 1)),
        'fStats': fStats,
        'pValues': pValues,
        'conclusion': "x Granger-causes y" if minPValue < 0.05 else "No Granger causality",
    }
