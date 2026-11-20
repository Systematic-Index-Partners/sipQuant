"""Forward, discount, convenience yield, zero and spread curves."""

import numpy as np


def forwardCurve(spotPrice, tenors, rates, storageCosts=None, convenienceYields=None):
    """Cost-of-carry forward curve, F(t) = S exp((r + c - y) t).

    Parameters
    ----------
    spotPrice : float
        Current spot price.
    tenors : array-like
        (m,) tenors in years.
    rates : float or array-like
        Scalar or (m,) risk-free rates.
    storageCosts : float or array-like, optional
        Scalar or (m,) storage cost rates. Default 0.
    convenienceYields : float or array-like, optional
        Scalar or (m,) convenience yields. Default 0.

    Returns
    -------
    dict
        tenors (m,), forwards (m,), baseSpot (float).
    """
    tenors = np.asarray(tenors, dtype=float)
    rates = np.asarray(rates, dtype=float)
    c = 0.0 if storageCosts is None else np.asarray(storageCosts, dtype=float)
    y = 0.0 if convenienceYields is None else np.asarray(convenienceYields, dtype=float)
    forwards = float(spotPrice) * np.exp((rates + c - y) * tenors)
    return {'tenors': tenors, 'forwards': forwards, 'baseSpot': float(spotPrice)}


def discountCurve(tenors, rates, method='linear'):
    """Discount factors exp(-r t) from continuously compounded zero rates.

    Parameters
    ----------
    tenors : array-like
        (m,) maturities in years.
    rates : array-like
        (m,) zero rates.
    method : {'linear', 'log_linear'}
        Interpolation convention recorded for later use with
        ``_interpDiscountCurve``; it does not alter the grid factors.

    Returns
    -------
    dict
        tenors (m,), discountFactors (m,), zeroRates (m,), method (str).
    """
    tenors = np.asarray(tenors, dtype=float)
    rates = np.asarray(rates, dtype=float)
    discountFactors = np.clip(np.exp(-rates * tenors), 1e-16, 1.0)
    return {'tenors': tenors, 'discountFactors': discountFactors,
            'zeroRates': rates, 'method': method}


def _interpDiscountCurve(tenors, discountFactors, t, method='linear'):
    """Interpolate the discount factor at maturity t, flat outside the grid."""
    tenors = np.asarray(tenors, dtype=float)
    discountFactors = np.asarray(discountFactors, dtype=float)
    if t <= tenors[0]:
        return float(discountFactors[0])
    if t >= tenors[-1]:
        return float(discountFactors[-1])
    idx = np.searchsorted(tenors, t) - 1
    frac = (t - tenors[idx]) / (tenors[idx + 1] - tenors[idx])
    df0, df1 = discountFactors[idx], discountFactors[idx + 1]
    if method == 'log_linear':
        return float(np.exp(np.log(df0) * (1.0 - frac) + np.log(df1) * frac))
    return float(df0 * (1.0 - frac) + df1 * frac)


def convenienceYieldCurve(spotPrice, futuresPrices, tenors, rates):
    """Bootstrap convenience yields from futures prices, y(t) = r - ln(F / S) / t.

    Parameters
    ----------
    spotPrice : float
        Spot price.
    futuresPrices : array-like
        (m,) futures prices.
    tenors : array-like
        (m,) maturities in years (positive).
    rates : float or array-like
        Scalar or (m,) risk-free rates.

    Returns
    -------
    dict
        tenors (m,), convenienceYields (m,), impliedForwards (m,).
    """
    spotPrice = float(spotPrice)
    futuresPrices = np.asarray(futuresPrices, dtype=float)
    tenors = np.asarray(tenors, dtype=float)
    rates = np.asarray(rates, dtype=float)
    convYields = rates - np.log(futuresPrices / spotPrice + 1e-16) / (tenors + 1e-16)
    return {'tenors': tenors, 'convenienceYields': convYields,
            'impliedForwards': spotPrice * np.exp(rates * tenors)}


def bootstrapZeroCurve(maturities, couponRates, faceValue=100.0):
    """Bootstrap zero rates from par coupon bonds with annual coupons.

    Each discount factor solves ``P_i = (F - C_i sum_{j<i} df_j) / (F + C_i)``
    for a bond priced at par.

    Parameters
    ----------
    maturities : array-like
        (m,) sorted maturities in integer years.
    couponRates : array-like
        (m,) annual par coupon rates.
    faceValue : float, optional
        Face value. Default 100.

    Returns
    -------
    dict
        maturities (m,), zeroRates (m,), discountFactors (m,).
    """
    maturities = np.asarray(maturities, dtype=float)
    couponRates = np.asarray(couponRates, dtype=float)
    fv = float(faceValue)
    dfs = np.zeros(len(maturities))
    for i, C in enumerate(couponRates * fv):
        dfs[i] = max((fv - C * dfs[:i].sum()) / (fv + C + 1e-16), 1e-10)
    zeroRates = np.where(maturities > 0, -np.log(dfs) / np.where(maturities > 0, maturities, 1.0), 0.0)
    return {'maturities': maturities, 'zeroRates': zeroRates, 'discountFactors': dfs}


def spreadCurve(baseRates, spreadBps, tenors):
    """Add a basis spread in basis points to a base rate curve.

    Parameters
    ----------
    baseRates : float or array-like
        Scalar or (m,) base zero rates.
    spreadBps : float or array-like
        Scalar or (m,) spread in basis points.
    tenors : array-like
        (m,) tenors.

    Returns
    -------
    dict
        tenors (m,), adjustedRates (m,), baseRates (m,), spreadBps (m,).
    """
    tenors = np.asarray(tenors, dtype=float)
    shape = (len(tenors),)
    baseRates = np.broadcast_to(np.asarray(baseRates, dtype=float), shape).copy()
    spreadBps = np.broadcast_to(np.asarray(spreadBps, dtype=float), shape).copy()
    return {'tenors': tenors, 'adjustedRates': baseRates + spreadBps / 10000.0,
            'baseRates': baseRates, 'spreadBps': spreadBps}
