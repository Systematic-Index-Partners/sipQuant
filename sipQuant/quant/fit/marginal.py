"""Marginal distribution fitting with information criteria."""

import numpy as np

from ..._math import logGamma


def fitDistribution(data, distType='normal'):
    """Fit a marginal distribution by maximum likelihood or method of moments.

    Normal and lognormal use maximum likelihood; Student-t and gamma use moment
    estimators. The Student-t log-likelihood is a Gaussian proxy at the fitted scale.

    Parameters
    ----------
    data : array-like
        Observations (1-D). Non-positive values are dropped for lognormal and gamma.
    distType : {'normal', 'lognormal', 't', 'gamma'}
        Distribution family.

    Returns
    -------
    dict
        ``params`` (dict of fitted parameters), ``logLik``, ``aic`` and ``bic``.

    Raises
    ------
    ValueError
        If ``distType`` is not one of the supported families.
    """
    x = np.asarray(data, dtype=float).flatten()
    n = len(x)

    def gaussianLogLik(v, mu, sigma):
        return float(-0.5 * len(v) * np.log(2 * np.pi * sigma ** 2) - 0.5 * np.sum((v - mu) ** 2) / sigma ** 2)

    if distType == 'normal':
        mu, sigma = float(x.mean()), max(float(x.std(ddof=1)), 1e-12)
        params, logLik = {'mu': mu, 'sigma': sigma}, gaussianLogLik(x, mu, sigma)
    elif distType == 'lognormal':
        logX = np.log(x[x > 0])
        mu, sigma = float(logX.mean()), max(float(logX.std(ddof=1)), 1e-12)
        params, logLik = {'mu': mu, 'sigma': sigma}, gaussianLogLik(logX, mu, sigma) - float(np.sum(logX))
    elif distType == 't':
        mu = float(x.mean())
        xc = x - mu
        var = float(np.var(xc, ddof=1))
        kurt = float(np.mean(xc ** 4) / max(np.mean(xc ** 2) ** 2, 1e-12))
        df = max(4.0 + 6.0 / (kurt - 3.0) if kurt > 3.0 else 30.0, 2.1)
        sigma = max(float(np.sqrt(var * (df - 2) / df)), 1e-12)
        params, logLik = {'mu': mu, 'sigma': sigma, 'df': df}, gaussianLogLik(x, mu, sigma)
    elif distType == 'gamma':
        x = x[x > 0]
        mu, var = float(x.mean()), max(float(x.var(ddof=1)), 1e-12)
        shape, scale = mu ** 2 / var, var / mu
        params = {'shape': shape, 'scale': scale}
        logLik = float((shape - 1) * np.sum(np.log(x)) - np.sum(x) / scale
                       - len(x) * (shape * np.log(scale) + float(logGamma(shape))))
    else:
        raise ValueError(f"distType must be 'normal', 'lognormal', 't', or 'gamma'. Got '{distType}'.")

    k = len(params)
    return {'params': params, 'logLik': logLik, 'aic': -2 * logLik + 2 * k, 'bic': -2 * logLik + k * np.log(n)}
