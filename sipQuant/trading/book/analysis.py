"""P&L attribution, scenario shocks, book summary and margin estimates."""

import numpy as np

from .greeks import _directionSign, netGreeks


def pnlAttribution(positions, priceMoves, volMoves=None, timeDecay=None):
    """Attribute P&L with a first-order Taylor expansion per Greek.

    ``dPnL = delta*dS + 0.5*gamma*dS^2 + vega*dVol + theta*dT``, scaled by
    notional and direction.

    Parameters
    ----------
    positions : list of dict
        Position dicts; ``marketId`` defaults to ``'default'``.
    priceMoves : dict
        ``{marketId: dS}``; unmatched markets fall back to ``'default'`` then 0.
    volMoves : dict, optional
        ``{marketId: dVol}`` with the same fallback; omitted means no vega P&L.
    timeDecay : float, optional
        Calendar days elapsed; omitted means no theta P&L.

    Returns
    -------
    dict
        ``totalPnL``, ``deltaComponent``, ``gammaComponent``, ``vegaComponent``,
        ``thetaComponent`` and ``totalByPosition`` (ndarray).

    Raises
    ------
    ValueError
        If a position direction is not recognised.
    """
    volMoves = volMoves or {}
    days = float(timeDecay or 0.0)
    rows = np.zeros((len(positions), 4))
    for i, pos in enumerate(positions):
        scale = _directionSign(pos['direction']) * float(pos['notional'])
        g = pos['greeks']
        marketId = pos.get('marketId', 'default')
        dS = priceMoves.get(marketId, priceMoves.get('default', 0.0))
        dVol = volMoves.get(marketId, volMoves.get('default', 0.0))
        rows[i] = scale * np.array([g['delta'] * dS, 0.5 * g['gamma'] * dS ** 2,
                                    g['vega'] * dVol, g['theta'] * days])
    delta, gamma, vega, theta = (float(c) for c in rows.sum(axis=0))
    return {
        'totalPnL': delta + gamma + vega + theta,
        'deltaComponent': delta,
        'gammaComponent': gamma,
        'vegaComponent': vega,
        'thetaComponent': theta,
        'totalByPosition': rows.sum(axis=1),
    }


def scenarioShock(positions, scenarios):
    """Estimate book P&L under uniform price and volatility shocks.

    Gamma is included in ``pnl`` but not reported separately.

    Parameters
    ----------
    positions : list of dict
        Position dicts as accepted by :func:`netGreeks`.
    scenarios : list of dict
        Each with ``name``, ``priceShock`` (dS) and ``volShock`` (dVol).

    Returns
    -------
    dict
        ``scenarioResults``: one dict per scenario with ``name``, ``pnl``,
        ``deltaContrib`` and ``vegaContrib``.

    Raises
    ------
    ValueError
        If a position direction is not recognised.
    """
    results = []
    for scenario in scenarios:
        dS = float(scenario.get('priceShock', 0.0))
        dVol = float(scenario.get('volShock', 0.0))
        deltaCont = vegaCont = gammaCont = 0.0
        for pos in positions:
            scale = _directionSign(pos['direction']) * float(pos['notional'])
            g = pos['greeks']
            deltaCont += scale * g['delta'] * dS
            gammaCont += scale * 0.5 * g['gamma'] * dS ** 2
            vegaCont += scale * g['vega'] * dVol
        results.append({
            'name': scenario['name'],
            'pnl': deltaCont + gammaCont + vegaCont,
            'deltaContrib': deltaCont,
            'vegaContrib': vegaCont,
        })
    return {'scenarioResults': results}


def bookSummary(positions):
    """Summarise book composition by instrument type.

    Parameters
    ----------
    positions : list of dict
        Position dicts as accepted by :func:`netGreeks`.

    Returns
    -------
    dict
        ``totalNotional``, ``nPositions``, ``byInstrument`` (notional per
        ``instrumentType``), ``netGreeks`` and ``concentrationRisk`` (largest
        single-position share of notional, 0 for an empty book).
    """
    if len(positions) == 0:
        return {
            'totalNotional': 0.0,
            'nPositions': 0,
            'byInstrument': {},
            'netGreeks': dict.fromkeys(('delta', 'gamma', 'vega', 'theta', 'rho'), 0.0),
            'concentrationRisk': 0.0,
        }
    notionals = np.array([float(p['notional']) for p in positions])
    totalNotional = float(notionals.sum())
    byInstrument = {}
    for pos, notional in zip(positions, notionals):
        iType = str(pos.get('instrumentType', 'unknown'))
        byInstrument[iType] = byInstrument.get(iType, 0.0) + float(notional)
    return {
        'totalNotional': totalNotional,
        'nPositions': len(positions),
        'byInstrument': byInstrument,
        'netGreeks': netGreeks(positions),
        'concentrationRisk': float(notionals.max() / totalNotional) if totalNotional > 0 else 0.0,
    }


def marginEstimate(positions, initialMarginRate=0.1, variationMarginBuffer=0.05):
    """Estimate initial and variation margin for the book.

    Margin ignores direction. Initial margin is ``sum(notional * rate * |delta|)``;
    variation margin is ``buffer * sum(|theta / 252| * notional)``.

    Parameters
    ----------
    positions : list of dict
        Position dicts as accepted by :func:`netGreeks`.
    initialMarginRate : float, optional
        Fraction of notional per unit of absolute delta.
    variationMarginBuffer : float, optional
        Multiplier on daily theta decay (252-day convention).

    Returns
    -------
    dict
        ``initialMargin``, ``variationMargin`` and ``totalMargin``.
    """
    initialMargin = 0.0
    variationMargin = 0.0
    for pos in positions:
        notional = float(pos['notional'])
        initialMargin += notional * initialMarginRate * abs(pos['greeks']['delta'])
        variationMargin += abs(pos['greeks']['theta'] / 252.0) * notional
    variationMargin *= variationMarginBuffer
    return {
        'initialMargin': initialMargin,
        'variationMargin': variationMargin,
        'totalMargin': initialMargin + variationMargin,
    }
