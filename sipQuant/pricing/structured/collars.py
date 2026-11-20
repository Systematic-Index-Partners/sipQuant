"""Analytic structured products: three-way collars, participating forwards and collared swaps."""

import numpy as np

from ..options.vanilla import blackScholes
from ...trading.otc.swaps import commoditySwap


def _black76(F, K, T, r, sigma, optType):
    """Black-76 option on a forward, via Black-Scholes with the carry set to the discount rate."""
    return blackScholes(F, K, T, r, sigma, q=r, optType=optType)


def threeWayCollar(S, putBuyStrike, putSellStrike, callSellStrike, T, r, sigma,
                   notional=1.0, q=0.0, side='consumer'):
    """Price a three-way collar.

    The producer buys a put at ``putBuyStrike``, sells a lower put at
    ``putSellStrike`` and sells a call at ``callSellStrike``. The consumer
    holds the mirror image. Each leg is valued with Black-Scholes-Merton.

    Parameters
    ----------
    S : float
        Spot price.
    putBuyStrike : float
        Strike of the purchased put (producer view).
    putSellStrike : float
        Strike of the sold put, normally below ``putBuyStrike``.
    callSellStrike : float
        Strike of the sold call.
    T : float
        Time to expiry in years.
    r : float
        Risk-free rate.
    sigma : float
        Volatility.
    notional : float, optional
        Contract quantity.
    q : float, optional
        Continuous yield or cost-of-carry offset.
    side : {'consumer', 'producer'}
        Perspective of the holder; the consumer sign is the opposite of the producer.

    Returns
    -------
    dict
        ``price`` (net premium, positive when paid by the holder), ``legs`` (list of
        dicts with ``type``, ``strike``, ``position`` and ``premium``) and ``delta``.

    Raises
    ------
    ValueError
        If ``side`` is not ``'consumer'`` or ``'producer'``.

    References
    ----------
    Hull, "Options, Futures, and Other Derivatives"; Black and Scholes (1973).
    """
    if side not in ('consumer', 'producer'):
        raise ValueError(f"side must be 'consumer' or 'producer': got '{side}'.")
    sign = 1.0 if side == 'producer' else -1.0
    specs = (('put', putBuyStrike, 1.0), ('put', putSellStrike, -1.0), ('call', callSellStrike, -1.0))
    legs = []
    price = delta = 0.0
    for optType, strike, position in specs:
        res = blackScholes(S, strike, T, r, sigma, q=q, optType=optType)
        weight = sign * position * notional
        legs.append({'type': optType, 'strike': float(strike), 'position': weight,
                     'premium': weight * res['price']})
        price += weight * res['price']
        delta += weight * res['delta']
    return {'price': float(price), 'legs': legs, 'delta': float(delta)}


def participatingForward(F, K, T, r, sigma, participation, notional=1.0):
    """Price a participating forward (producer view).

    The holder buys a put at ``K`` and sells ``participation`` units of a call at
    the same strike, keeping upside beyond ``K`` in proportion ``1 - participation``.
    The zero-cost strike solves ``put(K) = participation * call(K)``.

    Parameters
    ----------
    F : float
        Forward price.
    K : float
        Common strike.
    T : float
        Time to expiry in years.
    r : float
        Discount rate.
    sigma : float
        Black-76 volatility.
    participation : float
        Fraction of the call sold, between 0 and 1.
    notional : float, optional
        Contract quantity.

    Returns
    -------
    dict
        ``price`` (net premium paid), ``putPremium``, ``callPremium``, ``delta`` and
        ``zeroCostStrike``.

    References
    ----------
    Black (1976), "The pricing of commodity contracts".
    """
    put = _black76(F, K, T, r, sigma, 'put')
    call = _black76(F, K, T, r, sigma, 'call')
    lo, hi = 1e-6 * F, 10.0 * F
    for _ in range(80):
        mid = 0.5 * (lo + hi)
        gap = _black76(F, mid, T, r, sigma, 'put')['price'] - participation * _black76(F, mid, T, r, sigma, 'call')['price']
        lo, hi = (mid, hi) if gap < 0.0 else (lo, mid)
    return {
        'price': float(notional * (put['price'] - participation * call['price'])),
        'putPremium': float(notional * put['price']),
        'callPremium': float(notional * call['price']),
        'delta': float(notional * (put['delta'] - participation * call['delta'])),
        'zeroCostStrike': float(0.5 * (lo + hi)),
    }


def collaredSwap(fixedPrice, indexCurve, notional, schedule, r, sigma, cap=None, floor=None):
    """Value a fixed-for-floating swap with an optional cap and floor on the floating leg.

    The holder receives the floating index and pays ``fixedPrice``. A ``cap`` sells a
    Black-76 call and a ``floor`` buys a Black-76 put on each fixing.

    Parameters
    ----------
    fixedPrice : float
        Fixed price leg.
    indexCurve : array-like
        Forward index price at each fixing.
    notional : float
        Quantity per period.
    schedule : array-like
        Fixing tenors in years.
    r : float
        Discount rate.
    sigma : float
        Black-76 volatility.
    cap : float or None, optional
        Cap strike on the floating price.
    floor : float or None, optional
        Floor strike on the floating price.

    Returns
    -------
    dict
        ``price`` (swap NPV plus option strip), ``swapNpv``, ``optionValue`` and
        ``periods`` (list of dicts with ``t``, ``capValue`` and ``floorValue``).

    References
    ----------
    Black (1976), "The pricing of commodity contracts".
    """
    swapNpv = commoditySwap(fixedPrice, indexCurve, notional, schedule, r)['npv']
    periods = []
    for F, t in zip(np.asarray(indexCurve, dtype=float), np.asarray(schedule, dtype=float)):
        capValue = -notional * _black76(F, cap, t, r, sigma, 'call')['price'] if cap is not None else 0.0
        floorValue = notional * _black76(F, floor, t, r, sigma, 'put')['price'] if floor is not None else 0.0
        periods.append({'t': float(t), 'capValue': float(capValue), 'floorValue': float(floorValue)})
    optionValue = sum(p['capValue'] + p['floorValue'] for p in periods)
    return {'price': float(swapNpv + optionValue), 'swapNpv': float(swapNpv),
            'optionValue': float(optionValue), 'periods': periods}
