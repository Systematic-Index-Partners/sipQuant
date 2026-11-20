"""Tail index estimation."""

import numpy as np


def hillEstimator(returns, threshold=None):
    """Hill estimator of the tail index from loss exceedances.

    Parameters
    ----------
    returns : array-like
        (T,) return array.
    threshold : float or None
        Loss threshold. If None, the 90th percentile of positive losses.

    Returns
    -------
    dict
        xi : mean log exceedance ratio, NaN with fewer than two exceedances.
        threshold : threshold used.
        nExceedances : number of losses above the threshold.

    References
    ----------
    Hill, B. M. (1975). A simple general approach to inference about the tail
    of a distribution. Annals of Statistics, 3(5).
    """
    losses = -np.asarray(returns, dtype=float)
    losses = losses[losses > 0]
    if threshold is None:
        threshold = np.percentile(losses, 90.0) if len(losses) else 0.0
    exceedances = losses[losses > threshold]
    k = len(exceedances)
    xi = float(np.mean(np.log(exceedances / threshold))) if k >= 2 else float('nan')
    return {'xi': xi, 'threshold': float(threshold), 'nExceedances': k}
