"""OTC position and index specification containers."""

from ._core import _VALID_DIRECTIONS, _VALID_WEIGHTS_METHODS

_GREEK_NAMES = ('delta', 'gamma', 'vega', 'theta', 'rho')


def OTCPosition(instrumentType, direction, notional, strikeOrFixed,
                expiry, counterpartyId, greeks=None):
    """Validated OTC position record for book aggregation.

    A standard structure lets aggregation work regardless of instrument
    type. Greeks default to zero.

    Parameters
    ----------
    instrumentType : str
        Instrument type (e.g. 'commodity_swap', 'collar', 'physical_forward').
    direction : str
        One of 'buy', 'sell', 'pay_fixed', 'receive_fixed', 'long', 'short'.
    notional : float
        Position notional (tonnes, bales, MWh), positive.
    strikeOrFixed : float
        Strike price (options) or fixed rate (swaps).
    expiry : any
        Contract expiry date.
    counterpartyId : str
        Counterparty identifier.
    greeks : dict, optional
        Keys among delta, gamma, vega, theta, rho. Missing keys are zero.

    Returns
    -------
    dict
        type : 'OTCPosition'.
        instrumentType, direction (lower-cased), notional, strikeOrFixed,
        expiry, counterpartyId : as supplied.
        greeks : dict with all five greeks as floats.

    Raises
    ------
    ValueError
        If direction is invalid or notional is non-positive.
    """
    direction = str(direction).lower()
    if direction not in _VALID_DIRECTIONS:
        raise ValueError(
            f"direction must be one of {sorted(_VALID_DIRECTIONS)}: got '{direction}'."
        )
    notional = float(notional)
    if notional <= 0:
        raise ValueError(f"notional must be positive: got {notional}.")
    greeks = greeks or {}
    return {
        'type': 'OTCPosition',
        'instrumentType': str(instrumentType),
        'direction': direction,
        'notional': notional,
        'strikeOrFixed': float(strikeOrFixed),
        'expiry': expiry,
        'counterpartyId': str(counterpartyId),
        'greeks': {g: float(greeks.get(g, 0.0)) for g in _GREEK_NAMES},
    }


def IndexSpec(name, version, constituents, weightsMethod, rollRule, effectiveDate):
    """Index methodology specification.

    Records the methodology version pinned to each calculation date, so no
    retroactive change is possible.

    Parameters
    ----------
    name : str
        Index name (e.g. 'SIP-AHI-001').
    version : str
        Methodology version (e.g. '1.0').
    constituents : list of str
        Market or grade identifiers contributing to the index.
    weightsMethod : {'equal', 'volume', 'liquidity', 'custom'}
        Constituent weighting method.
    rollRule : str
        Roll logic description (e.g. 'monthly_last_business_day').
    effectiveDate : any
        Date from which this version is effective.

    Returns
    -------
    dict
        type : 'IndexSpec'.
        name, version, rollRule, effectiveDate : as supplied.
        constituents : list.
        weightsMethod : lower-cased method.

    Raises
    ------
    ValueError
        If weightsMethod is not recognised or constituents is empty.
    """
    weightsMethod = str(weightsMethod).lower()
    if weightsMethod not in _VALID_WEIGHTS_METHODS:
        raise ValueError(
            f"weightsMethod must be one of {sorted(_VALID_WEIGHTS_METHODS)}: "
            f"got '{weightsMethod}'."
        )
    constituents = list(constituents)
    if len(constituents) == 0:
        raise ValueError("IndexSpec must have at least one constituent.")
    return {
        'type': 'IndexSpec',
        'name': str(name),
        'version': str(version),
        'constituents': constituents,
        'weightsMethod': weightsMethod,
        'rollRule': str(rollRule),
        'effectiveDate': effectiveDate,
    }
