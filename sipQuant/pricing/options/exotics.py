"""Spread, barrier and Asian option pricing."""

import numpy as np

from ..._math import normCdf, normPdf
from .vanilla import blackScholes


def spread(S1, S2, K, T, r, sigma1, sigma2, rho, q1=0.0, q2=0.0, optType='call'):
    """Price a spread option on S1 - S2 with Kirk's approximation.

    Parameters
    ----------
    S1, S2 : float
        Spot prices of asset 1 and asset 2.
    K : float
        Strike on the spread.
    T : float
        Time to expiry in years.
    r : float
        Risk-free rate.
    sigma1, sigma2 : float
        Volatilities.
    rho : float
        Correlation between the assets.
    q1, q2 : float, optional
        Dividend or convenience yields.
    optType : {'call', 'put'}
        Option type.

    Returns
    -------
    dict
        price, delta1, delta2, gamma1, gamma2, vega1, vega2.

    References
    ----------
    Kirk (1995).
    """
    F1 = S1 * np.exp((r - q1) * T)
    F2 = S2 * np.exp((r - q2) * T)
    F2K = F2 + K
    expRT = np.exp(-r * T)

    if F2K <= 0:
        out = dict.fromkeys(('price', 'delta1', 'delta2', 'gamma1', 'gamma2', 'vega1', 'vega2'), 0.0)
        if optType == 'call':
            out['price'] = max(F1 - F2 - K, 0.0) * expRT
        return out

    w = F2 / F2K
    sigmaKirk = np.sqrt(sigma1 ** 2 - 2.0 * rho * sigma1 * sigma2 * w + (sigma2 * w) ** 2)
    sqrtT = np.sqrt(T)
    d1 = (np.log(F1 / F2K) + 0.5 * sigmaKirk ** 2 * T) / (sigmaKirk * sqrtT)
    d2 = d1 - sigmaKirk * sqrtT
    phi = 1.0 if optType == 'call' else -1.0

    price = phi * expRT * (F1 * normCdf(phi * d1) - F2K * normCdf(phi * d2))
    delta1 = phi * expRT * normCdf(phi * d1)
    delta2 = -phi * expRT * normCdf(phi * d2)
    nd1 = normPdf(d1)

    return {'price': float(price), 'delta1': float(delta1), 'delta2': float(delta2),
            'gamma1': float(expRT * nd1 / (F1 * sigmaKirk * sqrtT)),
            'gamma2': float(expRT * nd1 / (F2K * sigmaKirk * sqrtT)),
            'vega1': float(expRT * F1 * nd1 * sqrtT),
            'vega2': float(expRT * F2 * nd1 * sqrtT)}


def _barrierPrice(S, K, T, r, sigma, H, q, optType, barrierType, rebate):
    """Reiner-Rubinstein barrier price without Greeks."""
    mu = (r - q - 0.5 * sigma ** 2) / sigma ** 2
    lam = np.sqrt(mu ** 2 + 2.0 * r / sigma ** 2)
    sv = sigma * np.sqrt(T)

    x1 = np.log(S / K) / sv + (1 + mu) * sv
    x2 = np.log(S / H) / sv + (1 + mu) * sv
    y1 = np.log(H ** 2 / (S * K)) / sv + (1 + mu) * sv
    y2 = np.log(H / S) / sv + (1 + mu) * sv

    expQT = np.exp(-q * T)
    expRT = np.exp(-r * T)
    HSmu = (H / S) ** (2 * mu)

    def term(phi, x, scale):
        return phi * scale * (S * expQT * normCdf(phi * x) - K * expRT * normCdf(phi * (x - sv)))

    def A(phi):
        return term(phi, x1, 1.0)

    def B(phi):
        return term(phi, x2, 1.0)

    def C(phi):
        return term(phi, y1, HSmu)

    def D(phi):
        return term(phi, y2, HSmu)

    yShift = y2 - sv
    rebateVal = rebate * expRT * normCdf(yShift if 'down' in barrierType else -yShift)

    if 'out' in barrierType:
        if optType == 'call':
            if barrierType == 'down-and-out':
                price = A(1) - C(1) + rebateVal if K >= H else A(1) - D(1) + rebateVal
            else:
                price = rebateVal if K >= H else A(1) - B(1) + C(-1) - D(-1) + rebateVal
        else:
            if barrierType == 'up-and-out':
                price = -A(-1) + C(-1) + rebateVal if K <= H else -A(-1) + D(-1) + rebateVal
            else:
                price = rebateVal if K <= H else -A(-1) + B(-1) - C(1) + D(1) + rebateVal
    else:
        vanilla = blackScholes(S, K, T, r, sigma, q, optType)['price']
        price = vanilla - _barrierPrice(S, K, T, r, sigma, H, q, optType,
                                        barrierType.replace('in', 'out'), rebate)

    return float(price)


def barrier(S, K, T, r, sigma, barrierLevel, q=0.0, optType='call',
            barrierType='down-and-out', rebate=0.0):
    """Price a barrier option analytically, with finite-difference Greeks.

    Parameters
    ----------
    S, K, T, r, sigma : float
        Spot, strike, time to expiry in years, risk-free rate, volatility.
    barrierLevel : float
        Barrier level H.
    q : float, optional
        Dividend or convenience yield.
    optType : {'call', 'put'}
        Option type.
    barrierType : {'down-and-out', 'down-and-in', 'up-and-out', 'up-and-in'}
        Barrier direction and knock behaviour.
    rebate : float, optional
        Rebate paid if the barrier is hit.

    Returns
    -------
    dict
        price, delta, gamma, vega, rho, theta.

    References
    ----------
    Reiner and Rubinstein (1991), "Breaking Down the Barriers", Risk.
    """
    def f(S=S, T=T, r=r, sigma=sigma):
        return _barrierPrice(S, K, T, r, sigma, barrierLevel, q, optType, barrierType, rebate)

    price = f()
    hS = 0.01 * S
    pUp = f(S=S + hS)
    pDown = f(S=S - hS)
    hV = 0.001
    hR = 0.0001
    hT = 1.0 / 252.0
    theta = (f(T=T - hT) - price) / hT if T > hT else 0.0

    return {'price': price,
            'delta': float((pUp - pDown) / (2.0 * hS)),
            'gamma': float((pUp - 2.0 * price + pDown) / hS ** 2),
            'vega': float((f(sigma=sigma + hV) - price) / hV),
            'rho': float((f(r=r + hR) - price) / hR),
            'theta': float(theta)}


def asian(S, K, T, r, sigma, q=0.0, nSteps=100, nSims=10000,
          optType='call', avgType='geometric'):
    """Price an average-price Asian option.

    The geometric average uses the Turnbull-Wakeman closed form. The
    arithmetic average uses antithetic Monte Carlo with a fixed seed; its
    delta and gamma are bump-and-reprice and vega, rho, theta are zero.

    Parameters
    ----------
    S, K, T, r, sigma : float
        Spot, strike, time to expiry in years, risk-free rate, volatility.
    q : float, optional
        Dividend or convenience yield.
    nSteps : int, optional
        Number of averaging steps.
    nSims : int, optional
        Monte Carlo paths (arithmetic only).
    optType : {'call', 'put'}
        Option type.
    avgType : {'geometric', 'arithmetic'}
        Averaging convention.

    Returns
    -------
    dict
        price, delta, gamma, vega, rho, theta; arithmetic adds stderr.

    References
    ----------
    Turnbull and Wakeman (1991); Kemna and Vorst (1990).
    """
    if avgType == 'geometric':
        sigmaAdj = sigma * np.sqrt((nSteps + 1) * (2 * nSteps + 1) / (6.0 * nSteps ** 2))
        muAdj = 0.5 * (r - q - 0.5 * sigma ** 2)
        rAdj = r - q - muAdj + 0.5 * sigmaAdj ** 2
        return blackScholes(S, K, T, rAdj, sigmaAdj, r - rAdj, optType)

    phi = 1.0 if optType == 'call' else -1.0
    dt = T / nSteps

    def payoffs(Sv):
        rng = np.random.default_rng(42)
        Z = rng.standard_normal((nSims // 2, nSteps))
        Z = np.vstack([Z, -Z])
        inc = (r - q - 0.5 * sigma ** 2) * dt + sigma * np.sqrt(dt) * Z
        avg = (Sv * np.exp(np.cumsum(inc, axis=1))).mean(axis=1)
        return np.exp(-r * T) * np.maximum(phi * (avg - K), 0.0)

    pv = payoffs(S)
    price = float(pv.mean())
    hS = 0.01 * S
    pUp = payoffs(S + hS).mean()
    pDown = payoffs(S - hS).mean()

    return {'price': price, 'stderr': float(pv.std() / np.sqrt(len(pv))),
            'delta': float((pUp - pDown) / (2.0 * hS)),
            'gamma': float((pUp - 2.0 * price + pDown) / hS ** 2),
            'vega': 0.0, 'rho': 0.0, 'theta': 0.0}
