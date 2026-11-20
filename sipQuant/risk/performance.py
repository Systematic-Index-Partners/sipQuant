"""Drawdown, risk-adjusted performance, rolling volatility and benchmark-relative risk."""

import numpy as np
from numpy.lib.stride_tricks import sliding_window_view


def maxDrawdown(prices):
    """Maximum drawdown of a price series.

    Parameters
    ----------
    prices : array-like
        (T,) price array.

    Returns
    -------
    dict
        maxDrawdown : worst peak-to-trough decline, negative or zero.
        peakIdx : index of the peak preceding the trough.
        troughIdx : index of the trough.
        drawdowns : (T,) drawdown at each point.
    """
    prices = np.asarray(prices, dtype=float)
    runningMax = np.maximum.accumulate(prices)
    drawdowns = (prices - runningMax) / (runningMax + 1e-16)
    troughIdx = int(drawdowns.argmin())
    return {
        'maxDrawdown': float(drawdowns[troughIdx]),
        'peakIdx': int(prices[:troughIdx + 1].argmax()),
        'troughIdx': troughIdx,
        'drawdowns': drawdowns,
    }


def sortino(returns, rf=0.0, periodsPerYear=252):
    """Sortino ratio.

    Parameters
    ----------
    returns : array-like
        (T,) return array.
    rf : float
        Risk-free rate per period.
    periodsPerYear : int
        Annualisation factor.

    Returns
    -------
    dict
        sortino : annualised excess return over downside deviation.
        annualReturn : annualised mean return.
        downstdDev : annualised downside deviation.
    """
    returns = np.asarray(returns, dtype=float)
    excess = returns - rf
    annualReturn = returns.mean() * periodsPerYear
    downside = excess[excess < 0.0]
    downstdDev = np.sqrt((downside ** 2).mean() * periodsPerYear) if len(downside) else 1e-16
    return {
        'sortino': float((annualReturn - rf * periodsPerYear) / (downstdDev + 1e-16)),
        'annualReturn': float(annualReturn),
        'downstdDev': float(downstdDev),
    }


def calmar(returns, periodsPerYear=252):
    """Calmar ratio.

    Parameters
    ----------
    returns : array-like
        (T,) return array.
    periodsPerYear : int
        Annualisation factor.

    Returns
    -------
    dict
        calmar : annualised return over absolute maximum drawdown.
        annualReturn : annualised mean return.
        maxDrawdown : maximum drawdown of the compounded series.
    """
    returns = np.asarray(returns, dtype=float)
    annualReturn = returns.mean() * periodsPerYear
    mdVal = maxDrawdown(np.cumprod(1.0 + returns))['maxDrawdown']
    return {
        'calmar': float(annualReturn / (abs(mdVal) + 1e-16)),
        'annualReturn': float(annualReturn),
        'maxDrawdown': mdVal,
    }


def rollingVol(returns, window=21):
    """Rolling annualised volatility (252 periods per year).

    Parameters
    ----------
    returns : array-like
        (T,) return array.
    window : int
        Rolling window length.

    Returns
    -------
    numpy.ndarray
        (T - window + 1,) annualised sample standard deviation per window.
    """
    returns = np.asarray(returns, dtype=float)
    return sliding_window_view(returns, window).std(axis=1, ddof=1) * np.sqrt(252.0)


def beta(assetReturns, marketReturns):
    """CAPM beta by ordinary least squares.

    Parameters
    ----------
    assetReturns : array-like
        (T,) asset return array.
    marketReturns : array-like
        (T,) market return array.

    Returns
    -------
    dict
        beta : regression slope.
        alpha : regression intercept.
        rSquared : coefficient of determination.
    """
    y = np.asarray(assetReturns, dtype=float)
    x = np.asarray(marketReturns, dtype=float)
    betaVal = np.mean((x - x.mean()) * (y - y.mean())) / (np.mean((x - x.mean()) ** 2) + 1e-16)
    alphaVal = y.mean() - betaVal * x.mean()
    ssRes = np.sum((y - alphaVal - betaVal * x) ** 2)
    ssTot = np.sum((y - y.mean()) ** 2)
    return {'beta': float(betaVal), 'alpha': float(alphaVal), 'rSquared': float(1.0 - ssRes / (ssTot + 1e-16))}


def trackingError(portfolioReturns, benchmarkReturns):
    """Annualised tracking error and information ratio.

    Parameters
    ----------
    portfolioReturns : array-like
        (T,) portfolio return array.
    benchmarkReturns : array-like
        (T,) benchmark return array.

    Returns
    -------
    dict
        trackingError : annualised standard deviation of active returns.
        informationRatio : annualised active return over tracking error.
        activeReturns : (T,) portfolio minus benchmark.
    """
    active = np.asarray(portfolioReturns, dtype=float) - np.asarray(benchmarkReturns, dtype=float)
    te = active.std(ddof=1) * np.sqrt(252.0)
    return {
        'trackingError': float(te),
        'informationRatio': float(active.mean() * 252.0 / (te + 1e-16)),
        'activeReturns': active,
    }
