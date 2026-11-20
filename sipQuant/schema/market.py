"""Trade, quote and forward curve containers."""

import numpy as np


def TradeRecord(date, price, volume, grade, origin, destination, counterpartyId):
    """Validated container for a single physical trade observation.

    Physical trades are the primary data source for thin commodity markets
    and feed index calculation and proxy regression.

    Parameters
    ----------
    date : any
        Trade date.
    price : float
        Traded price, positive.
    volume : float
        Traded volume (tonnes, bales, units), positive.
    grade : str
        Quality specification at time of trade.
    origin : str
        Origin delivery point identifier.
    destination : str
        Destination delivery point identifier.
    counterpartyId : str
        Anonymised counterparty identifier.

    Returns
    -------
    dict
        type : 'TradeRecord'.
        date, price, volume, grade, origin, destination, counterpartyId : as supplied.

    Raises
    ------
    ValueError
        If price or volume is non-positive.
    """
    price = float(price)
    volume = float(volume)
    if price <= 0:
        raise ValueError(f"price must be positive: got {price}.")
    if volume <= 0:
        raise ValueError(f"volume must be positive: got {volume}.")
    return {
        'type': 'TradeRecord',
        'date': date,
        'price': price,
        'volume': volume,
        'grade': str(grade),
        'origin': str(origin),
        'destination': str(destination),
        'counterpartyId': str(counterpartyId),
    }


def QuoteSheet(date, bid, ask, mid, source, market, grade, tenor):
    """Validated OTC quote observation with full metadata.

    The mid price is the primary mark-to-model input when no physical trade
    has occurred.

    Parameters
    ----------
    date : any
        Quote date.
    bid : float or None
        Bid price, None if unavailable.
    ask : float or None
        Ask price, None if unavailable.
    mid : float
        Mid price.
    source : str
        Quote source (broker name or internal).
    market : str
        Market identifier.
    grade : str
        Grade specification.
    tenor : float
        Contract tenor in years (e.g. 0.25 for 3 months).

    Returns
    -------
    dict
        type : 'QuoteSheet'.
        date, bid, ask, mid, source, market, grade, tenor : as supplied, numerics as float.

    Raises
    ------
    ValueError
        If bid exceeds ask, or tenor is negative.
    """
    mid = float(mid)
    tenor = float(tenor)
    bid = None if bid is None else float(bid)
    ask = None if ask is None else float(ask)
    if bid is not None and ask is not None and bid > ask:
        raise ValueError(f"bid ({bid}) cannot exceed ask ({ask}).")
    if tenor < 0:
        raise ValueError(f"tenor must be non-negative: got {tenor}.")
    return {
        'type': 'QuoteSheet',
        'date': date,
        'bid': bid,
        'ask': ask,
        'mid': mid,
        'source': str(source),
        'market': str(market),
        'grade': str(grade),
        'tenor': tenor,
    }


def ForwardCurve(tenors, prices, baseDate, market, methodology='linear'):
    """Validated forward curve container.

    Forward curves are the primary input to OTC pricing functions.

    Parameters
    ----------
    tenors : array-like of float
        Contract tenors in years, non-negative and non-decreasing.
    prices : array-like of float
        Forward prices at each tenor, positive.
    baseDate : any
        Curve as-of date.
    market : str
        Market identifier.
    methodology : str, optional
        Interpolation methodology applied to the curve. Default 'linear'.

    Returns
    -------
    dict
        type : 'ForwardCurve'.
        tenors, prices : arrays.
        baseDate, market, methodology : as supplied.
        n : number of points.

    Raises
    ------
    ValueError
        If empty, lengths differ, tenors are negative or not monotone, or
        any price is non-positive.
    """
    tenors = np.asarray(tenors, dtype=float)
    prices = np.asarray(prices, dtype=float)
    if len(tenors) == 0:
        raise ValueError("ForwardCurve cannot be empty.")
    if len(tenors) != len(prices):
        raise ValueError(
            f"tenors and prices must have the same length: "
            f"got {len(tenors)} tenors and {len(prices)} prices."
        )
    if np.any(tenors < 0):
        raise ValueError("All tenors must be non-negative.")
    if not np.all(np.diff(tenors) >= 0):
        raise ValueError("tenors must be monotonically non-decreasing.")
    if np.any(prices <= 0):
        raise ValueError("All forward prices must be positive.")
    return {
        'type': 'ForwardCurve',
        'tenors': tenors,
        'prices': prices,
        'baseDate': baseDate,
        'market': str(market),
        'methodology': str(methodology),
        'n': len(tenors),
    }
