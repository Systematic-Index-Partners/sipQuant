"""Shared numerical primitives used across sipQuant. Internal module."""

import math

import numpy as np

_erf = np.frompyfunc(math.erf, 1, 1)
_lgamma = np.frompyfunc(math.lgamma, 1, 1)

_A = (-3.969683028665376e01, 2.209460984245205e02, -2.759285104469687e02,
      1.383577518672690e02, -3.066479806614716e01, 2.506628277459239e00)
_B = (-5.447609879822406e01, 1.615858368580409e02, -1.556989798598866e02,
      6.680131188771972e01, -1.328068155288572e01)
_C = (-7.784894002430293e-03, -3.223964580411365e-01, -2.400758277161838e00,
      -2.549732539343734e00, 4.374664141464968e00, 2.938163982698783e00)
_D = (7.784695709041462e-03, 3.224671290700398e-01, 2.445134137142996e00,
      3.754408661907416e00)


def normPdf(x):
    """Standard normal density."""
    x = np.asarray(x, dtype=float)
    return np.exp(-0.5 * x * x) / math.sqrt(2.0 * math.pi)


def normCdf(x):
    """Standard normal distribution function, exact to machine precision via ``math.erf``."""
    x = np.asarray(x, dtype=float)
    return 0.5 * (1.0 + np.asarray(_erf(x / math.sqrt(2.0)), dtype=float))


def normPpf(p):
    """Standard normal quantile: Acklam's rational approximation with one Halley refinement."""
    p = np.asarray(p, dtype=float)
    q = np.minimum(p, 1.0 - p)
    lo = q < 0.02425
    r = np.sqrt(-2.0 * np.log(np.where(lo & (q > 0), q, 0.5)))
    tail = (((((_C[0] * r + _C[1]) * r + _C[2]) * r + _C[3]) * r + _C[4]) * r + _C[5]) / \
           ((((_D[0] * r + _D[1]) * r + _D[2]) * r + _D[3]) * r + 1.0)
    u = q - 0.5
    s = u * u
    mid = (((((_A[0] * s + _A[1]) * s + _A[2]) * s + _A[3]) * s + _A[4]) * s + _A[5]) * u / \
          (((((_B[0] * s + _B[1]) * s + _B[2]) * s + _B[3]) * s + _B[4]) * s + 1.0)
    x = np.where(lo, tail, mid)
    x = np.where(p > 0.5, -x, x)
    e = normCdf(x) - p
    u = e * math.sqrt(2.0 * math.pi) * np.exp(0.5 * x * x)
    x = x - u / (1.0 + 0.5 * x * u)
    return np.where(p <= 0.0, -np.inf, np.where(p >= 1.0, np.inf, x))


def logGamma(x):
    """Natural log of the gamma function, elementwise via ``math.lgamma``."""
    return np.asarray(_lgamma(np.asarray(x, dtype=float)), dtype=float)


def skewness(x):
    """Sample skewness (biased, moment estimator)."""
    x = np.asarray(x, dtype=float)
    d = x - x.mean()
    m2 = np.mean(d * d)
    return float(np.mean(d ** 3) / m2 ** 1.5) if m2 > 0 else 0.0


def excessKurtosis(x):
    """Sample excess kurtosis (biased, moment estimator)."""
    x = np.asarray(x, dtype=float)
    d = x - x.mean()
    m2 = np.mean(d * d)
    return float(np.mean(d ** 4) / m2 ** 2 - 3.0) if m2 > 0 else 0.0
