"""Collars, swaptions and Monte Carlo Asian options on commodity underlyings."""

import numpy as np

from ..._math import normCdf, normPdf


def collar(S, capStrike, floorStrike, T, r, sigma, notional=1.0, q=0.0):
    """Price a long cap (call) and short floor (put) collar with Black-Scholes analytics.

    Parameters
    ----------
    S : float
        Spot price.
    capStrike : float
        Cap (call) strike.
    floorStrike : float
        Floor (put) strike.
    T : float
        Time to expiry in years.
    r : float
        Risk-free rate.
    sigma : float
        Volatility.
    notional : float, optional
        Contract notional.
    q : float, optional
        Continuous dividend or convenience yield.

    Returns
    -------
    dict
        ``price`` (cap minus floor), ``capPrice``, ``floorPrice`` and ``greeks``
        (``delta``, ``gamma``, ``vega``, ``theta``, ``rho``).

    References
    ----------
    Black and Scholes (1973); Merton (1973).
    """
    S, T, r, sigma, q, notional = (float(v) for v in (S, T, r, sigma, q, notional))
    capStrike, floorStrike = float(capStrike), float(floorStrike)
    sqrtT = np.sqrt(T)
    dq = np.exp(-q * T)
    dr = np.exp(-r * T)
    d1Cap = (np.log(S / capStrike) + (r - q + 0.5 * sigma ** 2) * T) / (sigma * sqrtT)
    d1Floor = (np.log(S / floorStrike) + (r - q + 0.5 * sigma ** 2) * T) / (sigma * sqrtT)
    d2Cap = d1Cap - sigma * sqrtT
    d2Floor = d1Floor - sigma * sqrtT

    capPrice = S * dq * normCdf(d1Cap) - capStrike * dr * normCdf(d2Cap)
    floorPrice = floorStrike * dr * normCdf(-d2Floor) - S * dq * normCdf(-d1Floor)

    thetaCall = (-S * dq * normPdf(d1Cap) * sigma / (2 * sqrtT)
                 - r * capStrike * dr * normCdf(d2Cap)
                 + q * S * dq * normCdf(d1Cap)) / 365.0
    thetaPut = (-S * dq * normPdf(d1Floor) * sigma / (2 * sqrtT)
                + r * floorStrike * dr * normCdf(-d2Floor)
                - q * S * dq * normCdf(-d1Floor)) / 365.0
    rhoCall = capStrike * T * dr * normCdf(d2Cap) / 100.0
    rhoPut = -floorStrike * T * dr * normCdf(-d2Floor) / 100.0

    return {
        'price': float((capPrice - floorPrice) * notional),
        'capPrice': float(capPrice * notional),
        'floorPrice': float(floorPrice * notional),
        'greeks': {
            'delta': float((dq * normCdf(d1Cap) - dq * normCdf(-d1Floor)) * notional),
            'gamma': float(dq * (normPdf(d1Cap) - normPdf(d1Floor)) / (S * sigma * sqrtT) * notional),
            'vega': float(S * dq * (normPdf(d1Cap) - normPdf(d1Floor)) * sqrtT * notional),
            'theta': float((thetaCall - thetaPut) * notional),
            'rho': float((rhoCall - rhoPut) * notional),
        },
    }


def swaption(fixedPrice, indexCurve, notional, schedule, r, sigma, T, optType='call'):
    """Price a swaption with Black's formula on the forward swap rate.

    The forward swap rate is sum(index * DF) / annuity with annuity = sum(DF).

    Parameters
    ----------
    fixedPrice : float
        Fixed price (strike) of the underlying swap.
    indexCurve : array-like
        Forward index prices.
    notional : float
        Notional.
    schedule : array-like
        Payment tenors in years.
    r : float
        Discount rate.
    sigma : float
        Black volatility.
    T : float
        Swaption expiry in years (at most the first payment tenor).
    optType : {'call', 'put'}
        ``'call'`` for a payer swaption, ``'put'`` for a receiver.

    Returns
    -------
    dict
        ``price``, ``forwardSwapRate``, ``annuity`` and ``greeks`` (``delta``, ``vega``,
        ``theta``). Non-positive ``T`` or ``sigma`` returns intrinsic value with zero Greeks.

    References
    ----------
    Black (1976).
    """
    indexCurve = np.asarray(indexCurve, dtype=float)
    schedule = np.asarray(schedule, dtype=float)
    notional, sigma, T = float(notional), float(sigma), float(T)
    df = np.exp(-float(r) * schedule)
    annuity = float(np.sum(df))
    F = float(np.sum(indexCurve * df) / annuity)
    K = float(fixedPrice)
    scale = annuity * notional

    if T <= 0 or sigma <= 0:
        intrinsic = max(F - K, 0.0) if optType == 'call' else max(K - F, 0.0)
        return {
            'price': float(intrinsic * scale),
            'forwardSwapRate': F,
            'annuity': annuity,
            'greeks': {'delta': 0.0, 'vega': 0.0, 'theta': 0.0},
        }

    sqrtT = np.sqrt(T)
    d1 = (np.log(F / K) + 0.5 * sigma ** 2 * T) / (sigma * sqrtT)
    d2 = d1 - sigma * sqrtT
    if optType == 'call':
        price = scale * (F * normCdf(d1) - K * normCdf(d2))
        delta = scale * normCdf(d1)
    else:
        price = scale * (K * normCdf(-d2) - F * normCdf(-d1))
        delta = -scale * normCdf(-d1)

    return {
        'price': float(price),
        'forwardSwapRate': F,
        'annuity': annuity,
        'greeks': {
            'delta': float(delta),
            'vega': float(scale * F * normPdf(d1) * sqrtT),
            'theta': float(-scale * F * normPdf(d1) * sigma / (2.0 * sqrtT) / 365.0),
        },
    }


def asianOption(S, K, T, r, sigma, nSims=10000, nSteps=50, optType='call', q=0.0, seed=None):
    """Price an arithmetic-average Asian option by Monte Carlo with antithetic variates.

    Parameters
    ----------
    S : float
        Spot price.
    K : float
        Strike price.
    T : float
        Maturity in years.
    r : float
        Risk-free rate.
    sigma : float
        Volatility.
    nSims : int, optional
        Number of paths (half base draws, half antithetic mirrors).
    nSteps : int, optional
        Number of averaging time steps.
    optType : {'call', 'put'}
        Option type.
    q : float, optional
        Continuous dividend or convenience yield.
    seed : int or None, optional
        Random seed for reproducibility.

    Returns
    -------
    dict
        ``price``, ``stderr`` and ``greeks`` (``delta``, ``vega``) by finite difference
        on common random numbers.

    References
    ----------
    Kemna and Vorst (1990).
    """
    S, K, T, r, sigma, q = (float(v) for v in (S, K, T, r, sigma, q))
    dt = T / nSteps
    halfSims = nSims // 2
    Z = np.random.default_rng(seed).standard_normal((halfSims, nSteps))
    df = np.exp(-r * T)
    sign = 1.0 if optType == 'call' else -1.0

    def averagePayoff(z, vol, spot=S):
        paths = spot * np.exp(np.cumsum((r - q - 0.5 * vol ** 2) * dt + vol * np.sqrt(dt) * z, axis=1))
        return np.maximum(sign * (paths.mean(axis=1) - K), 0.0)

    discounted = df * 0.5 * (averagePayoff(Z, sigma) + averagePayoff(-Z, sigma))
    price = float(np.mean(discounted))
    priceBump = float(np.mean(df * averagePayoff(Z, sigma, S * 1.01)))
    priceVega = float(np.mean(df * averagePayoff(Z, sigma + 0.01)))

    return {
        'price': price,
        'stderr': float(np.std(discounted) / np.sqrt(halfSims)),
        'greeks': {
            'delta': float((priceBump - price) / (S * 0.01)),
            'vega': float((priceVega - price) / 0.01),
        },
    }
