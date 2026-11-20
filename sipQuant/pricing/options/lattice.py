"""Binomial (CRR) and trinomial lattice pricing."""

import numpy as np


def binomial(S, K, T, r, sigma, q=0.0, N=100, optType='call', american=False):
    """Price a European or American option on a Cox-Ross-Rubinstein binomial tree.

    Delta and gamma are central finite differences on the spot; theta is
    reported as zero.

    Parameters
    ----------
    S, K, T, r, sigma : float
        Spot, strike, time to expiry in years, risk-free rate, volatility.
    q : float, optional
        Continuous dividend or convenience yield.
    N : int, optional
        Number of time steps.
    optType : {'call', 'put'}
        Option type.
    american : bool, optional
        Allow early exercise.

    Returns
    -------
    dict
        price, delta, gamma, theta.

    References
    ----------
    Cox, Ross and Rubinstein (1979).
    """
    dt = T / N
    u = np.exp(sigma * np.sqrt(dt))
    d = 1.0 / u
    p = (np.exp((r - q) * dt) - d) / (u - d)
    disc = np.exp(-r * dt)
    phi = 1.0 if optType == 'call' else -1.0

    def tree(Sv):
        j = np.arange(N + 1)
        V = np.maximum(phi * (Sv * u ** (N - j) * d ** j - K), 0.0)
        for i in range(N - 1, -1, -1):
            V = disc * (p * V[:-1] + (1 - p) * V[1:])
            if american:
                j = np.arange(i + 1)
                V = np.maximum(V, phi * (Sv * u ** (i - j) * d ** j - K))
        return float(V[0])

    price = tree(S)
    hS = 0.01 * S
    pUp = tree(S + hS)
    pDown = tree(S - hS)
    return {'price': price, 'delta': (pUp - pDown) / (2.0 * hS),
            'gamma': (pUp - 2.0 * price + pDown) / hS ** 2, 'theta': 0.0}


def trinomial(S, K, T, r, sigma, q=0.0, N=50, optType='call', american=False):
    """Price a European or American option on a trinomial tree.

    Parameters
    ----------
    S, K, T, r, sigma : float
        Spot, strike, time to expiry in years, risk-free rate, volatility.
    q : float, optional
        Continuous dividend or convenience yield.
    N : int, optional
        Number of time steps.
    optType : {'call', 'put'}
        Option type.
    american : bool, optional
        Allow early exercise.

    Returns
    -------
    dict
        price, delta, gamma, theta (zero).

    References
    ----------
    Boyle (1986).
    """
    dt = T / N
    dx = sigma * np.sqrt(3.0 * dt)
    nu = r - q - 0.5 * sigma ** 2
    var = (sigma ** 2 * dt + nu ** 2 * dt ** 2) / dx ** 2
    pu = 0.5 * (var + nu * dt / dx)
    pd = 0.5 * (var - nu * dt / dx)
    pm = 1.0 - pu - pd
    disc = np.exp(-r * dt)
    phi = 1.0 if optType == 'call' else -1.0

    SP = S * np.exp(np.arange(-N, N + 1) * dx)
    payoff = np.maximum(phi * (SP - K), 0.0)
    V = payoff
    for _ in range(N):
        Vnew = np.empty_like(V)
        Vnew[1:-1] = disc * (pu * V[2:] + pm * V[1:-1] + pd * V[:-2])
        Vnew[0] = disc * (pm * V[0] + pu * V[1])
        Vnew[-1] = disc * (pd * V[-2] + pm * V[-1])
        V = np.maximum(Vnew, payoff) if american else Vnew

    delta = (V[N + 1] - V[N - 1]) / (SP[N + 1] - SP[N - 1])
    gamma = ((V[N + 1] - V[N]) / (SP[N + 1] - SP[N])
             - (V[N] - V[N - 1]) / (SP[N] - SP[N - 1])) / (0.5 * (SP[N + 1] - SP[N - 1]))
    return {'price': float(V[N]), 'delta': float(delta),
            'gamma': float(gamma), 'theta': 0.0}
