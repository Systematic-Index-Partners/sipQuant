"""Market impact models and optimal execution and liquidation schedules."""

import numpy as np


def marketImpact(tradeSize, adv, model='almgren-chriss', eta=0.1, gamma=0.1):
    """Estimate the market impact of a trade.

    With participation ``x = tradeSize / adv``, permanent impact is ``gamma * x``
    and temporary impact is ``eta * x`` (linear) or ``eta * sqrt(x)`` (Almgren-Chriss).

    Parameters
    ----------
    tradeSize : float
        Trade size in the same units as ``adv``.
    adv : float
        Average daily volume.
    model : {'almgren-chriss', 'linear'}
        Impact model.
    eta : float, optional
        Temporary impact coefficient.
    gamma : float, optional
        Permanent impact coefficient.

    Returns
    -------
    dict
        ``permanentImpact``, ``temporaryImpact``, ``totalImpact`` and ``impactBps``.

    Raises
    ------
    ValueError
        If ``adv`` is not positive or ``model`` is unknown.

    References
    ----------
    Almgren and Chriss (2000), "Optimal execution of portfolio transactions".
    """
    adv = float(adv)
    if adv <= 0:
        raise ValueError(f"adv must be positive: got {adv}.")
    participation = float(tradeSize) / adv
    if model == 'linear':
        temporaryImpact = float(eta) * participation
    elif model == 'almgren-chriss':
        temporaryImpact = float(eta) * float(np.sqrt(participation))
    else:
        raise ValueError(f"model must be 'almgren-chriss' or 'linear': got '{model}'.")
    permanentImpact = float(gamma) * participation
    totalImpact = permanentImpact + temporaryImpact
    return {
        'permanentImpact': permanentImpact,
        'temporaryImpact': temporaryImpact,
        'totalImpact': totalImpact,
        'impactBps': totalImpact * 10000.0,
    }


def optimalExecution(totalShares, T, adv, sigma, eta=0.1, gamma=0.1, riskAversion=1e-6):
    """Compute the Almgren-Chriss optimal liquidation schedule.

    The trajectory is ``x(t) = x0 * sinh(kappa * (T - t)) / sinh(kappa * T)`` with
    ``kappa = sqrt(riskAversion * sigma^2 / eta)``, falling back to a uniform
    schedule when ``kappa * T`` is negligible.

    Parameters
    ----------
    totalShares : float
        Position size to unwind.
    T : int
        Number of trading periods.
    adv : float
        Average daily volume.
    sigma : float
        Daily price volatility as a fraction.
    eta : float, optional
        Temporary impact coefficient.
    gamma : float, optional
        Permanent impact coefficient.
    riskAversion : float, optional
        Risk-aversion parameter trading cost against variance.

    Returns
    -------
    dict
        ``schedule`` (shares per period, length T), ``trajectory`` (remaining shares,
        length T + 1), ``expectedCost``, ``expectedVariance`` and ``kappa``.

    Raises
    ------
    ValueError
        If ``T`` or ``eta`` is not positive.

    References
    ----------
    Almgren and Chriss (2000), "Optimal execution of portfolio transactions".
    """
    totalShares, adv, sigma, eta, gamma = (float(v) for v in (totalShares, adv, sigma, eta, gamma))
    T = int(T)
    if T <= 0:
        raise ValueError(f"T must be a positive integer: got {T}.")
    if eta <= 0:
        raise ValueError(f"eta must be positive: got {eta}.")
    kappa = float(np.sqrt(float(riskAversion) * sigma ** 2 / eta))
    t = np.arange(T + 1, dtype=float)
    sinhKappaT = np.sinh(kappa * T)
    if sinhKappaT < 1e-12:
        trajectory = totalShares * (1.0 - t / T)
    else:
        trajectory = totalShares * np.sinh(kappa * (T - t)) / sinhKappaT
    schedule = trajectory[:-1] - trajectory[1:]
    return {
        'schedule': schedule,
        'trajectory': trajectory,
        'expectedCost': float(0.5 * gamma * totalShares ** 2 / adv + eta * np.sum(schedule ** 2) / adv),
        'expectedVariance': float(sigma ** 2 * np.sum(trajectory[:-1] ** 2)),
        'kappa': kappa,
    }


def optimalLiquidation(position, adv, sigma, timeHorizon, costPerUnit=0.001):
    """Estimate TWAP and VWAP liquidation costs for a position.

    Per-period linear impact is ``0.1 * (q / adv) * q`` for uniform slice ``q``.
    TWAP cost adds fixed fees of ``|position| * costPerUnit``; VWAP cost is
    modelled as 90% of TWAP.

    Parameters
    ----------
    position : float
        Position size to liquidate.
    adv : float
        Average daily volume.
    sigma : float
        Daily price volatility as a fraction (accepted for interface symmetry,
        not used in the cost model).
    timeHorizon : int
        Number of trading periods.
    costPerUnit : float, optional
        Fixed commission or fee per unit traded.

    Returns
    -------
    dict
        ``twapCost``, ``vwapCost``, ``liquidationSchedule`` (uniform slices),
        ``estimatedSlippage`` and ``marketImpactCost`` (both the summed impact).

    Raises
    ------
    ValueError
        If ``timeHorizon`` or ``adv`` is not positive.
    """
    adv = float(adv)
    timeHorizon = int(timeHorizon)
    if timeHorizon <= 0:
        raise ValueError(f"timeHorizon must be positive: got {timeHorizon}.")
    if adv <= 0:
        raise ValueError(f"adv must be positive: got {adv}.")
    slice_ = abs(float(position)) / timeHorizon
    marketImpactCost = 0.1 * (slice_ / adv) * slice_ * timeHorizon
    twapCost = marketImpactCost + abs(float(position)) * float(costPerUnit)
    return {
        'twapCost': twapCost,
        'vwapCost': twapCost * 0.9,
        'liquidationSchedule': np.full(timeHorizon, slice_),
        'estimatedSlippage': marketImpactCost,
        'marketImpactCost': marketImpactCost,
    }
