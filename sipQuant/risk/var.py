"""Value at Risk, expected shortfall and portfolio risk decomposition."""

import numpy as np

from .._math import normPdf, normPpf, skewness, excessKurtosis


def var(returns, alpha=0.05, method='historical'):
    """Value at Risk of a return series.

    Parameters
    ----------
    returns : array-like
        (T,) return array.
    alpha : float
        Significance level (0.05 gives 95% VaR).
    method : {'historical', 'parametric', 'cornish_fisher'}
        Empirical quantile, Gaussian quantile, or Gaussian quantile adjusted
        for sample skewness and excess kurtosis.

    Returns
    -------
    dict
        var : loss quantile, positive for a loss.
        method : method used.

    Raises
    ------
    ValueError
        If ``method`` is not recognised.

    References
    ----------
    Cornish, E. A. and Fisher, R. A. (1938). Moments and cumulants in the
    specification of distributions.
    """
    returns = np.asarray(returns, dtype=float)
    if method == 'historical':
        value = -np.percentile(returns, 100.0 * alpha)
    elif method in ('parametric', 'cornish_fisher'):
        z = float(normPpf(alpha))
        if method == 'cornish_fisher':
            s, k = skewness(returns), excessKurtosis(returns)
            z = z + (z ** 2 - 1.0) * s / 6.0 + (z ** 3 - 3.0 * z) * k / 24.0 - (2.0 * z ** 3 - 5.0 * z) * s ** 2 / 36.0
        value = -(returns.mean() + z * returns.std(ddof=1))
    else:
        raise ValueError(f"Unknown method '{method}'. Use 'historical', 'parametric', or 'cornish_fisher'.")
    return {'var': float(value), 'method': method}


def cvar(returns, alpha=0.05, method='historical'):
    """Conditional VaR (expected shortfall) of a return series.

    Parameters
    ----------
    returns : array-like
        (T,) return array.
    alpha : float
        Significance level.
    method : {'historical', 'parametric'}
        Any other value falls back to the historical estimate.

    Returns
    -------
    dict
        cvar : mean loss beyond VaR, positive for a loss.
        var : VaR under the same method.
        method : method requested.
    """
    returns = np.asarray(returns, dtype=float)
    varVal = var(returns, alpha=alpha, method=method)['var']
    if method == 'parametric':
        value = -(returns.mean() - returns.std(ddof=1) * float(normPdf(normPpf(alpha))) / (alpha + 1e-16))
    else:
        tail = returns[returns <= -varVal]
        value = -tail.mean() if len(tail) else varVal
    return {'cvar': float(value), 'var': varVal, 'method': method}


def portfolioVar(weights, returns, alpha=0.05, method='historical'):
    """Portfolio VaR and CVaR from a weight vector and asset return matrix.

    Parameters
    ----------
    weights : array-like
        (n,) weight vector.
    returns : array-like
        (T, n) return matrix.
    alpha : float
        Significance level.
    method : {'historical', 'parametric'}

    Returns
    -------
    dict
        var : portfolio VaR.
        cvar : portfolio expected shortfall.
        portfolioReturns : (T,) weighted return series.
    """
    portRets = np.asarray(returns, dtype=float) @ np.asarray(weights, dtype=float)
    return {
        'var': var(portRets, alpha, method)['var'],
        'cvar': cvar(portRets, alpha, method)['cvar'],
        'portfolioReturns': portRets,
    }


def componentVar(weights, returns, alpha=0.05):
    """Parametric marginal and component VaR of a portfolio.

    Component VaR is the Euler allocation of portfolio VaR: the components
    sum exactly to the portfolio VaR.

    Parameters
    ----------
    weights : array-like
        (n,) weight vector.
    returns : array-like
        (T, n) return matrix.
    alpha : float
        Significance level.

    Returns
    -------
    dict
        var : parametric portfolio VaR.
        marginalVar : (n,) derivative of VaR with respect to each weight.
        componentVar : (n,) weight times marginal VaR.
        pctContribution : (n,) component VaR as a fraction of portfolio VaR.
    """
    weights = np.asarray(weights, dtype=float)
    returns = np.asarray(returns, dtype=float)
    mu = returns.mean(axis=0)
    cov = np.atleast_2d(np.cov(returns, rowvar=False))
    sigma = np.sqrt(weights @ cov @ weights)
    z = float(normPpf(alpha))
    marginal = -mu - z * (cov @ weights) / sigma
    component = weights * marginal
    total = component.sum()
    return {
        'var': float(total),
        'marginalVar': marginal,
        'componentVar': component,
        'pctContribution': component / total,
    }


def stressTest(positions, shocks):
    """Scenario P&L of a book under instantaneous return shocks.

    Parameters
    ----------
    positions : array-like
        (n,) market values per position, signed (negative for shorts).
    shocks : array-like
        (n,) shock vector or (S, n) matrix of S scenarios, as fractional returns.

    Returns
    -------
    dict
        pnl : (S,) scenario P&L.
        worstPnl : lowest scenario P&L.
        worstScenario : index of the worst scenario.
    """
    pnl = np.atleast_2d(np.asarray(shocks, dtype=float)) @ np.asarray(positions, dtype=float)
    worst = int(pnl.argmin())
    return {'pnl': pnl, 'worstPnl': float(pnl[worst]), 'worstScenario': worst}
