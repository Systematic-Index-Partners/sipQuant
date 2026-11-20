"""Special functions and design-matrix helpers shared by the econometrics tests."""

import numpy as np

from ..._math import logGamma

_TINY = 1e-30


def _design(X, addConst=False):
    """Coerce predictors to a 2-D float array, optionally prepending a constant."""
    X = np.asarray(X, dtype=float)
    if X.ndim == 1:
        X = X.reshape(-1, 1)
    return np.column_stack([np.ones(len(X)), X]) if addConst else X


def _clip(v):
    """Replace near-zero values to keep continued fractions finite."""
    return _TINY if abs(v) < _TINY else v


def _logBeta(a, b):
    """Log beta function."""
    return logGamma(a) + logGamma(b) - logGamma(a + b)


def _betaCf(a, b, x, maxIter=100):
    """Continued fraction for the incomplete beta function."""
    qab, qap, qam = a + b, a + 1, a - 1
    c = 1.0
    d = 1.0 / _clip(1.0 - qab * x / qap)
    h = d
    for m in range(1, maxIter):
        m2 = 2 * m
        aa = m * (b - m) * x / ((qam + m2) * (a + m2))
        d = 1.0 / _clip(1.0 + aa * d)
        c = _clip(1.0 + aa / c)
        h *= d * c
        aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))
        d = 1.0 / _clip(1.0 + aa * d)
        c = _clip(1.0 + aa / c)
        delta = d * c
        h *= delta
        if abs(delta - 1.0) < 1e-8:
            break
    return h


def _betaInc(a, b, x):
    """Regularised incomplete beta function."""
    if x <= 0:
        return 0
    if x >= 1:
        return 1
    bt = np.exp(a * np.log(x) + b * np.log(1 - x) - _logBeta(a, b))
    if x < (a + 1) / (a + b + 2):
        return bt * _betaCf(a, b, x) / a
    return 1 - bt * _betaCf(b, a, 1 - x) / b


def _tCdfScalar(x, df):
    """Student's t CDF for a scalar x."""
    return 1.0 - 0.5 * _betaInc(df / 2, 0.5, df / (df + x**2))


def _tCdf(x, df):
    """Student's t CDF for scalar or array x."""
    x = np.asarray(x, dtype=float)
    out = np.array([_tCdfScalar(xi, df) for xi in x.flat]).reshape(x.shape)
    return float(out) if x.ndim == 0 else out


def _gammaInc(a, x):
    """Regularised lower incomplete gamma function."""
    if x < 0 or a <= 0:
        return 0.0
    logPrefix = -x + a * np.log(x) - logGamma(a)
    if x < a + 1:
        ap = a
        delta = 1.0 / a
        total = delta
        for _ in range(1, 100):
            ap += 1
            delta *= x / ap
            total += delta
            if delta < total * 1e-10:
                break
        return total * np.exp(logPrefix)
    b = x + 1 - a
    c = 1.0 / _TINY
    d = 1.0 / b
    h = d
    for i in range(1, 100):
        an = -i * (i - a)
        b += 2.0
        d = 1.0 / _clip(an * d + b)
        c = _clip(b + an / c)
        delta = d * c
        h *= delta
        if abs(delta - 1.0) < 1e-10:
            break
    return 1.0 - h * np.exp(logPrefix)


def _chiSqCdf(x, df):
    """Chi-squared cumulative distribution function."""
    return _gammaInc(df / 2, x / 2)


def _chiSqInv(p, df):
    """Inverse chi-squared distribution function by Newton iteration."""
    if p <= 0 or p >= 1:
        return np.nan
    x = df
    for _ in range(50):
        pdf = x ** (df / 2 - 1) * np.exp(-x / 2) / (2 ** (df / 2) * np.exp(logGamma(df / 2)))
        xNew = x - (_chiSqCdf(x, df) - p) / pdf
        if abs(xNew - x) < 1e-8:
            return xNew
        x = xNew
    return x
