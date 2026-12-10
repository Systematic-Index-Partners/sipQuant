"""Log elasticities and log-normal uncertainty bands for index formulas."""

import numpy as np


def elasticities(func, params, names=None, step=0.01):
    """Log elasticity of a formula to each parameter by central difference in logs.

    e_k = (ln f(p_k (1 + h)) - ln f(p_k (1 - h))) / (ln(1 + h) - ln(1 - h)),
    with all other parameters held at their given values.

    Parameters
    ----------
    func : callable
        Called as func(params) with a dict, returns a positive scalar or array.
    params : dict
        Parameter name to scalar or array value. Not mutated.
    names : sequence of str, optional
        Parameters to perturb. Defaults to every key of params.
    step : float
        Relative perturbation h.

    Returns
    -------
    dict
        Parameter name to elasticity, shaped like the output of func. Zero
        valued parameters have elasticity 0.
    """
    denom = np.log1p(step) - np.log1p(-step)
    result = {}
    for name in (params if names is None else names):
        p = np.asarray(params[name], dtype=float)
        up = func({**params, name: p * (1 + step)})
        down = func({**params, name: p * (1 - step)})
        e = (np.log(up) - np.log(down)) / denom
        result[name] = np.where(p == 0, 0.0, e) if np.ndim(p) else (0.0 if p == 0 else e)
    return result


def logBand(value, elasticities, logSE, z=1.645):
    """Uncertainty band on an index value from parameter log standard errors.

    Var(ln V) = sum_k e_k^2 se_k^2 over keys present in both dicts, and the
    band is value * exp(-+ z * sigma).

    Parameters
    ----------
    value : float or array-like
        Index value.
    elasticities : dict
        Parameter name to log elasticity.
    logSE : dict
        Parameter name to standard error of the log of that parameter.
    z : float
        Normal quantile of the band.

    Returns
    -------
    dict
        lower : value * exp(-z * sigma).
        upper : value * exp(z * sigma).
        sigma : standard deviation of ln V.
        complete : False if any parameter with |e_k| > 0.05 has a missing or
            NaN standard error in logSE.
    """
    variance = sum(np.asarray(e, dtype=float) ** 2 * np.asarray(logSE[k], dtype=float) ** 2
                   for k, e in elasticities.items() if k in logSE)
    sigma = np.sqrt(variance)
    value = np.asarray(value, dtype=float)
    return {
        'lower': value * np.exp(-z * sigma),
        'upper': value * np.exp(z * sigma),
        'sigma': sigma,
        'complete': not any(np.any(np.abs(e) > 0.05) and (k not in logSE or np.any(np.isnan(np.asarray(logSE[k], dtype=float))))
                            for k, e in elasticities.items()),
    }
