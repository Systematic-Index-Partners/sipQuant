"""Residual diagnostics: heteroskedasticity and autocorrelation tests."""

import numpy as np

from ._core import _chiSqCdf, _chiSqInv, _design
from .regression import ols

__all__ = ['whiteTest', 'breuschPaganTest', 'durbinWatson', 'ljungBox']


def _verdict(pValue):
    """Heteroskedasticity test conclusion at the 5 percent level."""
    return "Reject H0: homoskedasticity" if pValue < 0.05 else "Fail to reject H0"


def whiteTest(y, X, addConst=True):
    """
    White's test for heteroskedasticity.

    Squared OLS residuals are regressed on the predictors, their squares and
    cross products; ``n * R^2`` is referred to a chi-squared distribution.

    Parameters
    ----------
    y : array_like
        Dependent variable.
    X : array_like
        Independent variables.
    addConst : bool, optional
        Add a constant term to the main regression. Default True.

    Returns
    -------
    dict
        testStatistic, pValue, df, conclusion.

    References
    ----------
    White, H. (1980). A heteroskedasticity-consistent covariance matrix
    estimator and a direct test for heteroskedasticity.
    """
    residSq = ols(y, X, addConst=addConst)['residuals']**2
    XOrig = _design(X)
    n, k = XOrig.shape
    cross = [XOrig[:, i] * XOrig[:, j] for i in range(k) for j in range(i + 1, k)]
    XWhite = np.column_stack([XOrig, XOrig**2] + cross)

    testStat = n * ols(residSq, XWhite, addConst=True)['rSquared']
    dfTest = XWhite.shape[1]
    pValue = 1 - _chiSqCdf(testStat, dfTest)

    return {
        'testStatistic': testStat,
        'pValue': pValue,
        'df': dfTest,
        'conclusion': _verdict(pValue),
    }


def breuschPaganTest(y, X, addConst=True):
    """
    Breusch-Pagan test for heteroskedasticity.

    Parameters
    ----------
    y : array_like
        Dependent variable.
    X : array_like
        Independent variables.
    addConst : bool, optional
        Add a constant term. Default True.

    Returns
    -------
    dict
        testStatistic, pValue, df, conclusion.

    References
    ----------
    Breusch, T. and Pagan, A. (1979). A simple test for heteroskedasticity
    and random coefficient variation.
    """
    resid = ols(y, X, addConst=addConst)['residuals']
    residSqNorm = resid**2 / np.mean(resid**2)

    rSquared = ols(residSqNorm, X, addConst=addConst)['rSquared']
    testStat = 0.5 * rSquared * np.sum((residSqNorm - np.mean(residSqNorm))**2)

    dfTest = _design(X).shape[1]
    pValue = 1 - _chiSqCdf(testStat, dfTest)

    return {
        'testStatistic': testStat,
        'pValue': pValue,
        'df': dfTest,
        'conclusion': _verdict(pValue),
    }


def durbinWatson(residuals):
    """
    Durbin-Watson statistic for first-order autocorrelation.

    Values near 2 indicate no autocorrelation, below 2 positive and above 2
    negative autocorrelation.

    Parameters
    ----------
    residuals : array_like
        Residuals from a regression model.

    Returns
    -------
    float
        Durbin-Watson statistic.
    """
    residuals = np.asarray(residuals)
    return np.sum(np.diff(residuals)**2) / np.sum(residuals**2)


def ljungBox(residuals, lags=None):
    """
    Ljung-Box portmanteau test for autocorrelation.

    Parameters
    ----------
    residuals : array_like
        Residuals from a regression or time-series model.
    lags : int, optional
        Number of lags. Defaults to ``min(10, n // 5)``.

    Returns
    -------
    dict
        lags, autocorrelations, qStats, pValues, criticalValues.

    References
    ----------
    Ljung, G. and Box, G. (1978). On a measure of lack of fit in time series
    models.
    """
    residuals = np.asarray(residuals)
    n = len(residuals)
    if lags is None:
        lags = min(10, n // 5)

    denominator = np.sum(residuals**2)
    acf = np.array([np.sum(residuals[k:] * residuals[:-k]) / denominator for k in range(1, lags + 1)])
    lagRange = range(1, lags + 1)
    qStats = [n * (n + 2) * np.sum(acf[:l]**2 / (n - np.arange(1, l + 1))) for l in lagRange]

    return {
        'lags': list(lagRange),
        'autocorrelations': acf,
        'qStats': qStats,
        'pValues': [1 - _chiSqCdf(q, l) for q, l in zip(qStats, lagRange)],
        'criticalValues': [_chiSqInv(0.95, l) for l in lagRange],
    }
