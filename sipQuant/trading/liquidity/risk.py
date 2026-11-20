"""Liquidity-adjusted VaR, thin-market scoring and concentration risk."""

import numpy as np


def liquidityAdjustedVar(returns, volumes, alpha=0.05, spreadCost=None):
    """Compute liquidity-adjusted Value-at-Risk (LVAR).

    ``LVAR = VaR + 0.5 * spreadCost`` where VaR is the historical alpha-quantile
    loss. When ``spreadCost`` is omitted it is ``0.001 / sqrt(latestVol / meanVol)``.

    Parameters
    ----------
    returns : array-like of float
        Historical proportional returns.
    volumes : array-like of float
        Traded volume matching each return.
    alpha : float, optional
        Tail probability, 0.05 for 95% VaR.
    spreadCost : float or None, optional
        Bid-ask spread cost as a fraction of position value.

    Returns
    -------
    dict
        ``lvar``, ``var``, ``liquidityCost`` (half the spread) and ``spreadCost``.

    References
    ----------
    Bangia, Diebold, Schuermann and Stroughair (1999), "Modeling Liquidity Risk".
    """
    returns = np.asarray(returns, dtype=float)
    volumes = np.asarray(volumes, dtype=float)
    var = float(-np.percentile(returns, alpha * 100))
    if spreadCost is None:
        meanVol = float(np.mean(volumes))
        spreadCost = 0.001 / np.sqrt(volumes[-1] / meanVol) if meanVol > 0 else 0.001
    spreadCost = float(spreadCost)
    liquidityCost = 0.5 * spreadCost
    return {
        'lvar': var + liquidityCost,
        'var': var,
        'liquidityCost': liquidityCost,
        'spreadCost': spreadCost,
    }


def thinMarketScore(tradeRecords, window=30):
    """Score the liquidity of a thin commodity market.

    ``score = clip((nTrades / window) * (1 - |priceCV|), 0, 1)`` with
    ``priceCV = std(prices) / mean(prices)`` (0 if the mean price is not positive).
    All records are treated as inside the window.

    Parameters
    ----------
    tradeRecords : list of dict
        Trade records with ``price`` and ``volume``.
    window : int, optional
        Lookback window in days.

    Returns
    -------
    dict
        ``score`` in [0, 1] (higher is more liquid), ``nTrades``, ``avgVolume``,
        ``priceCV`` and ``window``. An empty list scores 0.
    """
    window = int(window)
    if len(tradeRecords) == 0:
        return {'score': 0.0, 'nTrades': 0, 'avgVolume': 0.0, 'priceCV': 0.0, 'window': window}
    prices = np.array([float(t['price']) for t in tradeRecords])
    volumes = np.array([float(t['volume']) for t in tradeRecords])
    nTrades = len(tradeRecords)
    meanPrice = float(prices.mean())
    priceCV = float(prices.std() / meanPrice) if meanPrice > 0 else 0.0
    return {
        'score': float(np.clip(nTrades / window * (1.0 - abs(priceCV)), 0.0, 1.0)),
        'nTrades': nTrades,
        'avgVolume': float(volumes.mean()),
        'priceCV': priceCV,
        'window': window,
    }


def concentrationRisk(positions, volumes):
    """Measure position concentration with the Herfindahl-Hirschman Index.

    The index uses absolute position sizes, so it is invariant to direction.

    Parameters
    ----------
    positions : array-like of float
        Signed position sizes.
    volumes : array-like of float
        Average daily volume for each position.

    Returns
    -------
    dict
        ``hhi`` in [1/n, 1], ``participationRates`` (``|position| / volume``, inf
        where volume is zero) and ``concentrationScore`` (equal to ``hhi``).
        An all-zero book returns zeros.
    """
    positions = np.asarray(positions, dtype=float)
    volumes = np.asarray(volumes, dtype=float)
    absPosns = np.abs(positions)
    total = float(absPosns.sum())
    if total == 0.0:
        return {'hhi': 0.0, 'participationRates': np.zeros(len(positions)), 'concentrationScore': 0.0}
    hhi = float(np.sum((absPosns / total) ** 2))
    with np.errstate(divide='ignore', invalid='ignore'):
        participationRates = np.where(volumes > 0, absPosns / volumes, np.inf)
    return {'hhi': hhi, 'participationRates': participationRates, 'concentrationScore': hhi}
