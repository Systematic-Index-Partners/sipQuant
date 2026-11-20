"""Commodity swaps and physically-settled forwards."""

import numpy as np


def commoditySwap(fixedPrice, indexCurve, notional, schedule, r):
    """Value a fixed-for-floating commodity swap.

    NPV is the sum over payment dates of (index - fixedPrice) * notional * exp(-r * t).

    Parameters
    ----------
    fixedPrice : float
        Fixed price leg.
    indexCurve : array-like
        Floating index price at each payment date.
    notional : float
        Contract notional per period.
    schedule : array-like
        Payment tenors in years, same length as ``indexCurve``.
    r : float
        Flat continuously compounded discount rate.

    Returns
    -------
    dict
        ``npv``, ``fixedLegPV``, ``floatLegPV`` and ``greeks`` (``delta``, ``dv01``).
    """
    indexCurve = np.asarray(indexCurve, dtype=float)
    schedule = np.asarray(schedule, dtype=float)
    df = np.exp(-float(r) * schedule)
    floatLegPV = float(np.sum(indexCurve * notional * df))
    fixedLegPV = float(np.sum(fixedPrice * notional * df))
    return {
        'npv': floatLegPV - fixedLegPV,
        'fixedLegPV': fixedLegPV,
        'floatLegPV': floatLegPV,
        'greeks': {
            'delta': float(np.sum(notional * df)),
            'dv01': float(np.sum(-schedule * notional * (indexCurve - fixedPrice) * df) * 0.0001),
        },
    }


def asianSwap(fixedPrice, indexPrices, notional, r, T):
    """Value an arithmetic-average price swap.

    NPV is (mean(indexPrices) - fixedPrice) * notional * exp(-r * T).

    Parameters
    ----------
    fixedPrice : float
        Fixed price leg.
    indexPrices : array-like
        Observed or projected index prices over the averaging period.
    notional : float
        Contract notional.
    r : float
        Discount rate.
    T : float
        Maturity in years.

    Returns
    -------
    dict
        ``npv``, ``averageIndex``, ``fixedPrice`` and ``dv01``.
    """
    averageIndex = float(np.mean(np.asarray(indexPrices, dtype=float)))
    npv = (averageIndex - float(fixedPrice)) * float(notional) * np.exp(-float(r) * float(T))
    return {
        'npv': float(npv),
        'averageIndex': averageIndex,
        'fixedPrice': float(fixedPrice),
        'dv01': float(-float(T) * npv * 0.0001),
    }


def physicalForward(F, deliveryTenor, r, storageCost=0.0, qualityPremium=0.0, notional=1.0):
    """Present value of a physically-settled forward contract.

    PV is (F + qualityPremium) * exp(-(r + storageCost) * T) * notional.

    Parameters
    ----------
    F : float
        Forward or futures price.
    deliveryTenor : float
        Time to delivery in years.
    r : float
        Risk-free rate.
    storageCost : float, optional
        Annualised storage cost rate.
    qualityPremium : float, optional
        Quality or grade premium added to ``F``.
    notional : float, optional
        Contract notional.

    Returns
    -------
    dict
        ``pv``, ``forwardPrice``, ``adjustedForward`` and ``greeks`` (``delta``, ``dv01``).
    """
    F = float(F)
    T = float(deliveryTenor)
    adjustedForward = F + float(qualityPremium)
    df = np.exp(-(float(r) + float(storageCost)) * T)
    pv = adjustedForward * df * float(notional)
    return {
        'pv': float(pv),
        'forwardPrice': F,
        'adjustedForward': adjustedForward,
        'greeks': {
            'delta': float(df * notional),
            'dv01': float(-T * pv * 0.0001),
        },
    }
