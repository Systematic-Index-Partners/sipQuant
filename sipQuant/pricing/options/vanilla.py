"""Black-Scholes-Merton pricing and implied volatility."""

import numpy as np

from ..._math import normCdf, normPdf


def blackScholes(S, K, T, r, sigma, q=0.0, optType='call'):
    """Price a European option under Black-Scholes-Merton with analytical Greeks.

    Parameters
    ----------
    S : float
        Spot price.
    K : float
        Strike price.
    T : float
        Time to expiry in years. Non-positive values return intrinsic value.
    r : float
        Continuously compounded risk-free rate.
    sigma : float
        Annualised volatility.
    q : float, optional
        Continuous dividend or convenience yield.
    optType : {'call', 'put'}
        Option type.

    Returns
    -------
    dict
        price, delta, gamma, vega, rho, theta.

    References
    ----------
    Black and Scholes (1973); Merton (1973).
    """
    if T <= 0.0:
        intrinsic = max(S - K, 0.0) if optType == 'call' else max(K - S, 0.0)
        return {'price': intrinsic, 'delta': 0.0, 'gamma': 0.0,
                'vega': 0.0, 'rho': 0.0, 'theta': 0.0}

    sqrtT = np.sqrt(T)
    d1 = (np.log(S / K) + (r - q + 0.5 * sigma ** 2) * T) / (sigma * sqrtT)
    d2 = d1 - sigma * sqrtT
    expQT = np.exp(-q * T)
    expRT = np.exp(-r * T)
    nd1 = normPdf(d1)
    phi = 1.0 if optType == 'call' else -1.0
    Nd1 = normCdf(phi * d1)
    Nd2 = normCdf(phi * d2)

    price = phi * (S * expQT * Nd1 - K * expRT * Nd2)
    delta = phi * expQT * Nd1
    rho = phi * K * T * expRT * Nd2
    theta = (-S * expQT * nd1 * sigma / (2.0 * sqrtT)
             - phi * r * K * expRT * Nd2
             + phi * q * S * expQT * Nd1)
    gamma = expQT * nd1 / (S * sigma * sqrtT)
    vega = S * expQT * nd1 * sqrtT

    return {'price': float(price), 'delta': float(delta), 'gamma': float(gamma),
            'vega': float(vega), 'rho': float(rho), 'theta': float(theta)}


def impliedVol(price, S, K, T, r, optType='call', q=0.0, tol=1e-6, maxIter=100):
    """Implied volatility by Newton-Raphson on the Black-Scholes price.

    Parameters
    ----------
    price : float
        Observed market price.
    S, K, T, r : float
        Spot, strike, time to expiry in years, risk-free rate.
    optType : {'call', 'put'}
        Option type.
    q : float, optional
        Continuous dividend or convenience yield.
    tol : float, optional
        Absolute price tolerance.
    maxIter : int, optional
        Maximum number of Newton iterations.

    Returns
    -------
    float
        Implied volatility, or ``nan`` if vega vanishes or the iteration does
        not converge.
    """
    sigma = 0.3
    for _ in range(maxIter):
        res = blackScholes(S, K, T, r, sigma, q, optType)
        diff = res['price'] - price
        if abs(diff) < tol:
            return float(sigma)
        if res['vega'] < 1e-10:
            return np.nan
        sigma -= diff / res['vega']
        if sigma <= 0.0:
            sigma = 1e-4
    return np.nan
