"""Linear and robust regression estimators."""

import numpy as np

from ._core import _chiSqCdf, _design, _tCdf

__all__ = ['ols', 'huberRegression', 'theilSen', 'madVol']


def ols(y, X, addConst=True, robust=False, covType='HC3'):
    """
    Ordinary least squares regression with optional robust standard errors.

    Parameters
    ----------
    y : array_like
        Dependent variable (1-D).
    X : array_like
        Independent variables (2-D, or 1-D for a single predictor).
    addConst : bool, optional
        Prepend a column of ones. Default True.
    robust : bool, optional
        Use heteroskedasticity-robust standard errors. Default False.
    covType : str, optional
        Sandwich estimator: 'HC0', 'HC1', 'HC2', 'HC3' or 'HC4'. Default 'HC3'.

    Returns
    -------
    dict
        coefficients, stdErrors, tStats, pValues, confIntLower, confIntUpper,
        residuals, fittedValues, rSquared, adjRSquared, fStat, fPValue,
        nObs, df, sse, covMatrix.

    Raises
    ------
    ValueError
        If ``covType`` is not a recognised sandwich type.

    References
    ----------
    MacKinnon, J. and White, H. (1985). Some heteroskedasticity-consistent
    covariance matrix estimators with improved finite sample properties.
    """
    y = np.asarray(y).flatten()
    X = _design(np.asarray(X), addConst)
    n, k = X.shape

    XtXInv = np.linalg.inv(X.T @ X)
    beta = XtXInv @ X.T @ y
    yHat = X @ beta
    residuals = y - yHat
    df = n - k

    SST = np.sum((y - np.mean(y))**2)
    SSE = np.sum(residuals**2)
    rSquared = np.sum((yHat - np.mean(y))**2) / SST
    adjRSquared = 1 - (1 - rSquared) * (n - 1) / df

    if robust:
        if covType not in ('HC0', 'HC1', 'HC2', 'HC3', 'HC4'):
            raise ValueError("covType must be HC0, HC1, HC2, HC3, or HC4")
        u2 = residuals**2
        if covType != 'HC0':
            if covType == 'HC1':
                u2 = u2 * (n / df)
            else:
                h = np.einsum('ij,jk,ik->i', X, XtXInv, X)
                power = {'HC2': 1, 'HC3': 2, 'HC4': np.minimum(4, h / np.mean(h))}[covType]
                u2 = u2 / (1 - h)**power
        covMatrix = XtXInv @ (X.T @ (X * u2[:, np.newaxis])) @ XtXInv
    else:
        covMatrix = SSE / df * XtXInv
    stdErrors = np.sqrt(np.diag(covMatrix))

    tStats = beta / stdErrors
    pValues = 2 * (1 - _tCdf(np.abs(tStats), df))

    fStat = None
    fPValue = None
    if addConst and k > 1:
        rss0 = np.sum((y - np.mean(y))**2)
        fStat = ((rss0 - SSE) / (k - 1)) / (SSE / df)
        fPValue = 1 - _chiSqCdf(fStat * (k - 1), k - 1)

    return {
        'coefficients': beta,
        'stdErrors': stdErrors,
        'tStats': tStats,
        'pValues': pValues,
        'confIntLower': beta - 1.96 * stdErrors,
        'confIntUpper': beta + 1.96 * stdErrors,
        'residuals': residuals,
        'fittedValues': yHat,
        'rSquared': rSquared,
        'adjRSquared': adjRSquared,
        'fStat': fStat,
        'fPValue': fPValue,
        'nObs': n,
        'df': df,
        'sse': SSE,
        'covMatrix': covMatrix,
    }


def huberRegression(y, X, addConst=True, delta=1.345, maxIter=100, tol=1e-6):
    """
    Huber regression via iteratively reweighted least squares.

    Residuals are scaled by a MAD estimate and observations beyond ``delta``
    scaled residuals are down-weighted linearly.

    Parameters
    ----------
    y : array_like
        Dependent variable (1-D).
    X : array_like
        Independent variables.
    addConst : bool, optional
        Prepend a column of ones. Default True.
    delta : float, optional
        Huber threshold. Default 1.345.
    maxIter : int, optional
        Maximum IRLS iterations. Default 100.
    tol : float, optional
        Convergence tolerance on the coefficient change. Default 1e-6.

    Returns
    -------
    dict
        coefficients, stdErrors, tStats, pValues, residuals, fittedValues,
        rSquared, nObs, df.

    References
    ----------
    Huber, P. J. (1964). Robust estimation of a location parameter.
    """
    y = np.asarray(y, dtype=float).flatten()
    X = _design(X, addConst)
    n, k = X.shape

    beta = np.linalg.lstsq(X, y, rcond=None)[0]
    for _ in range(maxIter):
        resid = y - X @ beta
        mad = np.median(np.abs(resid - np.median(resid)))
        sigma = mad / 0.6745 if mad > 0 else 1.0
        u = np.abs(resid / sigma)
        w = np.where(u <= delta, 1.0, delta / np.where(u > 0, u, 1.0))
        XtW = X.T * w
        betaNew = np.linalg.solve(XtW @ X, XtW @ y)
        converged = np.max(np.abs(betaNew - beta)) < tol
        beta = betaNew
        if converged:
            break

    yHat = X @ beta
    resid = y - yHat
    df = n - k
    SST = np.sum((y - np.mean(y))**2)
    SSE = np.sum(resid**2)
    rSquared = 1 - SSE / SST if SST > 0 else 0.0

    sigma2 = SSE / df if df > 0 else 0.0
    stdErrors = np.sqrt(np.maximum(np.diag(sigma2 * np.linalg.pinv(X.T @ X)), 0))
    tStats = beta / np.where(stdErrors > 0, stdErrors, np.nan)
    pValues = 2 * (1 - _tCdf(np.abs(tStats), df))

    return {
        'coefficients': beta,
        'stdErrors': stdErrors,
        'tStats': tStats,
        'pValues': pValues,
        'residuals': resid,
        'fittedValues': yHat,
        'rSquared': rSquared,
        'nObs': n,
        'df': df,
    }


def theilSen(y, X):
    """
    Theil-Sen slope estimator.

    Each predictor slope is the median of all pairwise slopes. The intercept
    is the median of ``y - X @ slopes``.

    Parameters
    ----------
    y : array_like
        Dependent variable (1-D, length n).
    X : array_like
        Independent variables, 1-D or 2-D of shape (n, p).

    Returns
    -------
    dict
        coefficients (intercept prepended), intercept, slopes.

    References
    ----------
    Sen, P. K. (1968). Estimates of the regression coefficient based on
    Kendall's tau.
    """
    y = np.asarray(y, dtype=float).flatten()
    X = _design(X)
    n, p = X.shape
    i, j = np.triu_indices(n, 1)
    slopes = np.zeros(p)
    for col in range(p):
        dx = X[j, col] - X[i, col]
        valid = dx != 0
        if valid.any():
            slopes[col] = np.median((y[j] - y[i])[valid] / dx[valid])

    intercept = np.median(y - X @ slopes)
    return {
        'coefficients': np.concatenate([[intercept], slopes]),
        'intercept': intercept,
        'slopes': slopes,
    }


def madVol(returns, window=None):
    """
    Median absolute deviation volatility, ``1.4826 * median(|r - median(r)|)``.

    Parameters
    ----------
    returns : array_like
        Return series.
    window : int, optional
        Rolling window length. If None a single scalar is returned.

    Returns
    -------
    dict
        vol : float when ``window`` is None, otherwise an ndarray of length
        ``n - window + 1``.
    """
    r = np.asarray(returns, dtype=float).flatten()

    def mad(seg):
        return 1.4826 * np.median(np.abs(seg - np.median(seg)))

    if window is None:
        return {'vol': mad(r)}
    return {'vol': np.array([mad(r[i:i + window]) for i in range(len(r) - window + 1)])}
