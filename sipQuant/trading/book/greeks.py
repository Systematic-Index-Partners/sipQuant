"""Net Greeks and delta hedge ratios for the OTC book."""

import numpy as np

_LONG_DIRECTIONS = frozenset({'buy', 'long', 'receive_fixed'})
_SHORT_DIRECTIONS = frozenset({'sell', 'short', 'pay_fixed'})
_GREEKS = ('delta', 'gamma', 'vega', 'theta', 'rho')


def _directionSign(direction):
    """Return +1 for long, buy or receive_fixed and -1 for short, sell or pay_fixed."""
    d = str(direction).lower()
    if d in _LONG_DIRECTIONS:
        return 1.0
    if d in _SHORT_DIRECTIONS:
        return -1.0
    raise ValueError(f"Unrecognised direction '{direction}'.")


def netGreeks(positions):
    """Aggregate signed Greeks across all OTC positions in the book.

    Each contribution is ``greek * notional * sign`` with sign +1 for
    buy, long and receive_fixed and -1 for sell, short and pay_fixed.

    Parameters
    ----------
    positions : list of dict
        Position dicts with ``greeks`` (``delta``, ``gamma``, ``vega``, ``theta``,
        ``rho``), ``notional`` and ``direction``.

    Returns
    -------
    dict
        ``delta``, ``gamma``, ``vega``, ``theta`` and ``rho`` net of direction and notional.

    Raises
    ------
    ValueError
        If a position direction is not recognised.
    """
    total = dict.fromkeys(_GREEKS, 0.0)
    for pos in positions:
        scale = _directionSign(pos['direction']) * float(pos['notional'])
        for name in _GREEKS:
            total[name] += pos['greeks'][name] * scale
    return total


def hedgeRatios(positions, hedgeInstrumentDelta):
    """Compute the hedge instrument units needed to delta-hedge the book.

    ``hedgeUnits = -netDelta / hedgeInstrumentDelta``; the residual is measured
    after rounding the units to the nearest integer.

    Parameters
    ----------
    positions : list of dict
        Position dicts as accepted by :func:`netGreeks`.
    hedgeInstrumentDelta : float
        Delta of one hedge unit, for example 1.0 for a future.

    Returns
    -------
    dict
        ``hedgeUnits`` (negative means sell), ``netDelta`` and ``residualDelta``.

    Raises
    ------
    ValueError
        If ``hedgeInstrumentDelta`` is zero.
    """
    netDelta = netGreeks(positions)['delta']
    hedgeInstrumentDelta = float(hedgeInstrumentDelta)
    if hedgeInstrumentDelta == 0.0:
        raise ValueError("hedgeInstrumentDelta cannot be zero.")
    hedgeUnits = -netDelta / hedgeInstrumentDelta
    return {
        'hedgeUnits': hedgeUnits,
        'netDelta': netDelta,
        'residualDelta': netDelta + float(np.round(hedgeUnits)) * hedgeInstrumentDelta,
    }
