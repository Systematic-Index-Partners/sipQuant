"""Maximum-likelihood and moment-based distribution fits."""

import numpy as np

from ..._math import excessKurtosis, logGamma


def fitNormal(data):
    """Maximum-likelihood normal fit.

    Parameters
    ----------
    data : array-like
        (T,) observations.

    Returns
    -------
    dict
        ``mu``, ``sigma`` and the maximised ``logLik``.
    """
    data = np.asarray(data, dtype=float)
    mu = float(data.mean())
    sigma = max(float(data.std(ddof=0)), 1e-12)
    T = len(data)
    logLik = float(-T * np.log(sigma) - 0.5 * T * np.log(2.0 * np.pi)
                   - 0.5 * np.sum(((data - mu) / sigma) ** 2))
    return {'mu': mu, 'sigma': sigma, 'logLik': logLik}


def fitLognormal(data):
    """Maximum-likelihood lognormal fit.

    Parameters
    ----------
    data : array-like
        (T,) strictly positive observations.

    Returns
    -------
    dict
        Log-scale ``mu`` and ``sigma`` and the ``logLik`` including the Jacobian term.
    """
    logData = np.log(np.asarray(data, dtype=float) + 1e-16)
    result = fitNormal(logData)
    result['logLik'] -= float(np.sum(logData))
    return result


def fitT(data, maxIter=100):
    """Student-t fit by moments, iterating the degrees of freedom on residual kurtosis.

    Parameters
    ----------
    data : array-like
        (T,) observations.
    maxIter : int
        Maximum number of iterations.

    Returns
    -------
    dict
        ``mu``, ``sigma``, ``df`` and an approximate ``logLik``.
    """
    data = np.asarray(data, dtype=float)
    T = len(data)
    mu = float(data.mean())
    var = float(data.var(ddof=1))
    kurt = excessKurtosis(data)
    df = max(6.0 / kurt + 4.0, 2.1) if kurt > 0.1 else 30.0
    sigma = np.sqrt(max(var * (df - 2.0) / df, 1e-12))
    for _ in range(maxIter):
        kurtZ = excessKurtosis((data - mu) / (sigma + 1e-12))
        dfNew = max(6.0 / kurtZ + 4.0, 2.1) if kurtZ > 0.1 else min(df * 1.1, 100.0)
        sigma = np.sqrt(max(var * (dfNew - 2.0) / dfNew, 1e-12))
        converged = abs(dfNew - df) < 1e-6
        df = dfNew
        if converged:
            break
    z = (data - mu) / (sigma + 1e-12)
    logLik = float(T * (np.log(1.0 + 1.0 / (df - 1.0 + 1e-16)) * 0.5
                        - np.log(sigma + 1e-12)
                        - 0.5 * np.log(np.pi * df + 1e-16))
                   - (df + 1.0) / 2.0 * np.sum(np.log(1.0 + z ** 2 / (df + 1e-16))))
    return {'mu': mu, 'sigma': float(sigma), 'df': float(df), 'logLik': logLik}


def fitGamma(data):
    """Gamma fit by the method of moments.

    Parameters
    ----------
    data : array-like
        (T,) strictly positive observations.

    Returns
    -------
    dict
        ``shape``, ``scale`` and the ``logLik`` at the fitted parameters.
    """
    data = np.maximum(np.asarray(data, dtype=float), 1e-12)
    mu = float(data.mean())
    var = float(data.var(ddof=1))
    shape = max(mu * mu / (var + 1e-16), 1e-6)
    scale = max(var / (mu + 1e-16), 1e-6)
    logLik = float((shape - 1.0) * np.sum(np.log(data + 1e-16)) - np.sum(data) / scale
                   - len(data) * (shape * np.log(scale + 1e-16) + float(logGamma(shape))))
    return {'shape': float(shape), 'scale': float(scale), 'logLik': logLik}
