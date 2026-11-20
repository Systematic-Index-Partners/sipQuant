"""Universal schema object validation."""

import numpy as np

from ._core import _VALID_TYPES, _VALID_DIRECTIONS, _VALID_WEIGHTS_METHODS


def validate(obj):
    """Validate any sipQuant schema object.

    Runs type-specific checks and collects every failure.

    Parameters
    ----------
    obj : dict
        Object returned by a constructor in this package.

    Returns
    -------
    list of str
        Validation errors, empty if the object is valid.

    Examples
    --------
    >>> ps = PriceSeries([1, 2, 3], [10.0, 11.0, 12.0], 'broker_a', 'hay')
    >>> validate(ps)
    []
    """
    errors = []

    if not isinstance(obj, dict):
        return ['Object must be a dict.']

    objType = obj.get('type')
    if objType is None:
        return ["Object missing 'type' field."]
    if objType not in _VALID_TYPES:
        return [f"Unknown type '{objType}'. Valid types: {sorted(_VALID_TYPES)}."]

    if objType in ('PriceSeries', 'SparsePriceSeries'):
        if 'values' not in obj:
            errors.append("Missing 'values' field.")
        elif len(obj['values']) == 0:
            errors.append("'values' array is empty.")
        if 'dates' not in obj:
            errors.append("Missing 'dates' field.")
        elif 'values' in obj and len(obj['dates']) != len(obj['values']):
            errors.append(
                f"'dates' and 'values' length mismatch: "
                f"{len(obj['dates'])} vs {len(obj['values'])}."
            )
        if not obj.get('market'):
            errors.append("Missing or empty 'market' field.")

    elif objType == 'TradeRecord':
        price = obj.get('price')
        volume = obj.get('volume')
        if price is None or price <= 0:
            errors.append(f"'price' must be positive: got {price}.")
        if volume is None or volume <= 0:
            errors.append(f"'volume' must be positive: got {volume}.")
        for field in ('grade', 'origin', 'destination', 'counterpartyId'):
            if not obj.get(field):
                errors.append(f"Missing or empty '{field}' field.")

    elif objType == 'QuoteSheet':
        if obj.get('mid') is None:
            errors.append("'mid' is required.")
        bid = obj.get('bid')
        ask = obj.get('ask')
        if bid is not None and ask is not None and bid > ask:
            errors.append(f"bid ({bid}) > ask ({ask}).")
        if obj.get('tenor', -1) < 0:
            errors.append("'tenor' must be non-negative.")

    elif objType == 'ForwardCurve':
        tenors = obj.get('tenors')
        prices = obj.get('prices')
        if tenors is None or prices is None:
            errors.append("ForwardCurve missing 'tenors' or 'prices'.")
        else:
            tenors = np.asarray(tenors)
            prices = np.asarray(prices)
            if len(tenors) == 0:
                errors.append("'tenors' array is empty.")
            if len(tenors) != len(prices):
                errors.append(
                    f"'tenors' and 'prices' length mismatch: "
                    f"{len(tenors)} vs {len(prices)}."
                )
            if np.any(tenors < 0):
                errors.append("All tenors must be non-negative.")
            if len(tenors) > 1 and not np.all(np.diff(tenors) >= 0):
                errors.append("'tenors' must be monotonically non-decreasing.")
            if np.any(prices <= 0):
                errors.append("All forward prices must be positive.")

    elif objType == 'OTCPosition':
        if obj.get('direction') not in _VALID_DIRECTIONS:
            errors.append(
                f"'direction' must be one of {sorted(_VALID_DIRECTIONS)}: "
                f"got '{obj.get('direction')}'."
            )
        if obj.get('notional', 0) <= 0:
            errors.append(f"'notional' must be positive: got {obj.get('notional')}.")
        greeks = obj.get('greeks', {})
        for g in ('delta', 'gamma', 'vega', 'theta', 'rho'):
            if g not in greeks:
                errors.append(f"Greeks dict missing '{g}'.")

    elif objType == 'IndexSpec':
        if obj.get('weightsMethod') not in _VALID_WEIGHTS_METHODS:
            errors.append(
                f"'weightsMethod' must be one of {sorted(_VALID_WEIGHTS_METHODS)}."
            )
        if not obj.get('constituents'):
            errors.append("'constituents' must be a non-empty list.")
        if not obj.get('name'):
            errors.append("'name' is required.")
        if not obj.get('version'):
            errors.append("'version' is required.")

    return errors
