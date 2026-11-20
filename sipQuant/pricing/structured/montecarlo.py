"""Monte Carlo structured products: knock-out forwards and accumulators."""

import numpy as np


def knockOutForward(F, K, barrier, T, r, sigma, notional=1.0, nSims=20000, nSteps=100, seed=None):
    """Price a long forward struck at ``K`` that knocks out if the forward touches ``barrier``.

    The forward follows a driftless lognormal martingale monitored at ``nSteps``
    discrete dates. A barrier above ``F`` is an up barrier, below ``F`` a down barrier.
    Payoff is ``notional * (F_T - K)`` if never knocked out, else zero.

    Parameters
    ----------
    F : float
        Forward price.
    K : float
        Forward strike.
    barrier : float
        Knock-out level.
    T : float
        Time to maturity in years.
    r : float
        Discount rate.
    sigma : float
        Volatility.
    notional : float, optional
        Contract quantity.
    nSims : int, optional
        Number of simulated paths.
    nSteps : int, optional
        Monitoring dates per path.
    seed : int or None, optional
        Seed for reproducibility.

    Returns
    -------
    dict
        ``price``, ``stdErr`` and ``knockoutProb``.
    """
    rng = np.random.default_rng(seed)
    dt = T / nSteps
    z = rng.standard_normal((nSims, nSteps))
    paths = F * np.exp(np.cumsum(-0.5 * sigma ** 2 * dt + sigma * np.sqrt(dt) * z, axis=1))
    knocked = (paths.max(axis=1) >= barrier) if barrier > F else (paths.min(axis=1) <= barrier)
    pv = np.where(knocked, 0.0, notional * (paths[:, -1] - K)) * np.exp(-r * T)
    return {'price': float(pv.mean()), 'stdErr': float(pv.std(ddof=1) / np.sqrt(nSims)),
            'knockoutProb': float(knocked.mean())}


def accumulator(S, K, knockOut, T, r, sigma, qtyPerFix, nFixings, leverage=2.0, nSims=20000, seed=None):
    """Price an accumulator with a knock-out level and leveraged downside.

    At each of ``nFixings`` equally spaced fixings the holder buys ``qtyPerFix`` at
    ``K`` when spot is below ``knockOut`` and above ``K``, and ``leverage * qtyPerFix``
    when spot is below ``K``. The contract terminates at the first fixing with spot at
    or above ``knockOut``, with no accumulation on that date. Spot is lognormal with
    risk-neutral drift ``r``.

    Parameters
    ----------
    S : float
        Spot price.
    K : float
        Accumulation strike.
    knockOut : float
        Knock-out level, normally above ``S``.
    T : float
        Time to final fixing in years.
    r : float
        Risk-free rate.
    sigma : float
        Volatility.
    qtyPerFix : float
        Base quantity per fixing.
    nFixings : int
        Number of fixings.
    leverage : float, optional
        Quantity multiplier when spot is below ``K``.
    nSims : int, optional
        Number of simulated paths.
    seed : int or None, optional
        Seed for reproducibility.

    Returns
    -------
    dict
        ``price``, ``stdErr``, ``expectedQuantity`` and ``knockoutProb``.
    """
    rng = np.random.default_rng(seed)
    dt = T / nFixings
    times = dt * np.arange(1, nFixings + 1)
    z = rng.standard_normal((nSims, nFixings))
    spots = S * np.exp(np.cumsum((r - 0.5 * sigma ** 2) * dt + sigma * np.sqrt(dt) * z, axis=1))
    alive = np.cumprod(spots < knockOut, axis=1)
    qty = alive * qtyPerFix * np.where(spots < K, leverage, 1.0)
    pv = (qty * (spots - K) * np.exp(-r * times)).sum(axis=1)
    return {'price': float(pv.mean()), 'stdErr': float(pv.std(ddof=1) / np.sqrt(nSims)),
            'expectedQuantity': float(qty.sum(axis=1).mean()),
            'knockoutProb': float(1.0 - alive[:, -1].mean())}
