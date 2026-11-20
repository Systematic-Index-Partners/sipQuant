"""Price time series containers."""

import numpy as np


def PriceSeries(dates, values, source, market, grade=None):
    """Validated container for a regularly-spaced price time series.

    Parameters
    ----------
    dates : array-like
        Observation dates. Any comparable type (str, datetime, int ordinal).
    values : array-like of float
        Price observations, same length as dates.
    source : str
        Data source identifier (broker, exchange, internal).
    market : str
        Market identifier (e.g. 'alberta_hay_premium').
    grade : str, optional
        Grade specification (e.g. 'premium_bale_14pct_moisture').

    Returns
    -------
    dict
        type : 'PriceSeries'.
        dates, values : arrays.
        source, market : strings.
        grade : grade or None.
        n : number of observations.

    Raises
    ------
    ValueError
        If values is empty or dates and values have different lengths.
    """
    dates = np.asarray(dates)
    values = np.asarray(values, dtype=float)
    if len(values) == 0:
        raise ValueError("PriceSeries cannot be empty.")
    if len(dates) != len(values):
        raise ValueError(
            f"dates and values must have the same length: "
            f"got {len(dates)} dates and {len(values)} values."
        )
    return {
        'type': 'PriceSeries',
        'dates': dates,
        'values': values,
        'source': str(source),
        'market': str(market),
        'grade': grade,
        'n': len(values),
    }


def SparsePriceSeries(dates, values, source, market, maxGapDays=None):
    """Validated container for an irregularly-spaced price time series.

    Intended for markets with weekly, monthly or ad-hoc observations. Gap
    flags are stored for use in sparse interpolation routines.

    Parameters
    ----------
    dates : array-like
        Observation dates, monotonically non-decreasing.
    values : array-like of float
        Price observations, same length as dates.
    source : str
        Data source identifier.
    market : str
        Market identifier.
    maxGapDays : int, optional
        Gaps longer than this many days are flagged in 'gapFlags'.

    Returns
    -------
    dict
        type : 'SparsePriceSeries'.
        dates, values : arrays.
        source, market : strings.
        maxGapDays : the threshold or None.
        gapFlags : boolean array of length n-1, or None when no threshold is given or dates are not convertible to days.
        n : number of observations.

    Raises
    ------
    ValueError
        If values is empty or dates and values have different lengths.
    """
    dates = np.asarray(dates)
    values = np.asarray(values, dtype=float)
    if len(values) == 0:
        raise ValueError("SparsePriceSeries cannot be empty.")
    if len(dates) != len(values):
        raise ValueError(
            f"dates and values must have the same length: "
            f"got {len(dates)} dates and {len(values)} values."
        )
    gapFlags = None
    if maxGapDays is not None and len(dates) > 1:
        try:
            gapFlags = np.diff(dates.astype('datetime64[D]')).astype(int) > maxGapDays
        except (TypeError, ValueError):
            pass
    return {
        'type': 'SparsePriceSeries',
        'dates': dates,
        'values': values,
        'source': str(source),
        'market': str(market),
        'maxGapDays': maxGapDays,
        'gapFlags': gapFlags,
        'n': len(values),
    }
