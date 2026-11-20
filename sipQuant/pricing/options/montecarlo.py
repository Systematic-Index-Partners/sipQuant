"""Monte Carlo pricing with antithetic variates."""

import numpy as np


def monteCarlo(S, K, T, r, sigma, q=0.0, nSims=10000, nSteps=1,
               optType='call', seed=None):
    """Price a European option by Monte Carlo with antithetic variates.

    Greeks are bump-and-reprice finite differences on fresh draws.

    Parameters
    ----------
    S, K, T, r, sigma : float
        Spot, strike, time to expiry in years, risk-free rate, volatility.
    q : float, optional
        Continuous dividend or convenience yield.
    nSims : int, optional
        Number of paths (half are antithetic mirrors).
    nSteps : int, optional
        Time sub-steps per path.
    optType : {'call', 'put'}
        Option type.
    seed : int or None, optional
        Seed for the random generator.

    Returns
    -------
    dict
        price, stderr, delta, gamma, vega, rho, theta (zero).
    """
    rng = np.random.default_rng(seed)
    half = nSims // 2
    dt = T / nSteps
    disc = np.exp(-r * T)
    phi = 1.0 if optType == 'call' else -1.0

    def draw():
        Z = rng.standard_normal((half, nSteps))
        return np.vstack([Z, -Z])

    def pv(Sv, rv, sv, df):
        inc = (rv - q - 0.5 * sv ** 2) * dt + sv * np.sqrt(dt) * draw()
        return df * np.maximum(phi * (Sv * np.exp(inc.sum(axis=1)) - K), 0.0)

    first = pv(S, r, sigma, disc)
    price = float(first.mean())
    stderr = float(first.std() / np.sqrt(len(first)))

    hS = 0.01 * S
    pUp = float(pv(S + hS, r, sigma, disc).mean())
    pDown = float(pv(S - hS, r, sigma, disc).mean())
    hV = 0.001
    hR = 0.0001
    vega = (float(pv(S, r, sigma + hV, disc).mean()) - price) / hV
    rho = (float(pv(S, r + hR, sigma, np.exp(-(r + hR) * T)).mean()) - price) / hR

    return {'price': price, 'stderr': stderr,
            'delta': float((pUp - pDown) / (2.0 * hS)),
            'gamma': float((pUp - 2.0 * price + pDown) / hS ** 2),
            'vega': float(vega), 'rho': float(rho), 'theta': 0.0}
