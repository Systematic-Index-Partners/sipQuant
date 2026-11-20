"""Regression-based proxy construction for missing index values."""

import numpy as np


def proxyRegression(targetSeries, proxySeries, method='ols'):
    """Regress a target series on a proxy to reconstruct missing values.

    Parameters
    ----------
    targetSeries : array-like
        Dependent series.
    proxySeries : array-like
        Independent proxy series, same length.
    method : {'ols', 'huber'}
        Ordinary least squares, or iteratively reweighted least squares with
        Huber weights at 1.345 times the residual MAD.

    Returns
    -------
    dict
        coefficients : (1,) slope.
        intercept : intercept.
        rSquared : coefficient of determination clipped to [0, 1].
        predictedValues : fitted values.
        residuals : target minus fitted.

    Raises
    ------
    ValueError
        If lengths differ, fewer than two observations are given, or
        ``method`` is not recognised.
    """
    y = np.asarray(targetSeries, dtype=float)
    x = np.asarray(proxySeries, dtype=float)
    n = len(y)
    if n != len(x):
        raise ValueError(f"targetSeries and proxySeries must have the same length: got {n} and {len(x)}.")
    if n < 2:
        raise ValueError("At least 2 observations are required for regression.")
    if method not in ('ols', 'huber'):
        raise ValueError(f"method must be 'ols' or 'huber': got '{method}'.")

    X = np.column_stack([np.ones(n), x])
    coeffs = np.linalg.lstsq(X, y, rcond=None)[0]
    if method == 'huber':
        for _ in range(50):
            residuals = y - X @ coeffs
            mad = np.median(np.abs(residuals - np.median(residuals)))
            delta = 1.345 * mad if mad > 1e-10 else 1.0
            weights = np.where(np.abs(residuals) <= delta, 1.0, delta / np.maximum(np.abs(residuals), 1e-300))
            XtW = X.T * weights
            new = np.linalg.solve(XtW @ X + 1e-10 * np.eye(2), XtW @ y)
            done = np.max(np.abs(new - coeffs)) < 1e-8
            if not done:
                coeffs = new
            else:
                break

    predicted = X @ coeffs
    residuals = y - predicted
    ssTot = np.sum((y - y.mean()) ** 2)
    rSquared = float(np.clip(1.0 - np.sum(residuals ** 2) / ssTot, 0.0, 1.0)) if ssTot > 1e-12 else 0.0
    return {
        'coefficients': coeffs[1:],
        'intercept': float(coeffs[0]),
        'rSquared': rSquared,
        'predictedValues': predicted,
        'residuals': residuals,
    }
