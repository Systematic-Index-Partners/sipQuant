"""
sipQuant.physical.units: Mass units and price restatement for physical trade.

Port of the unit converter at https://sipglobally.com/tools/unit-converter/.
Every unit converts through kilograms. No FX is applied.

Constants
---------
MASS_UNITS : dict, unit code to (label, kg per unit).

Functions
---------
convertMass  : Convert a quantity between mass units.
restatePrice : Restate a price quoted per one unit into other units.
"""

KG_PER_LB = 0.45359237
KG_PER_SHORT_TON = 907.18474

MASS_UNITS = {
    'kg': ('Kilogram', 1.0),
    't': ('Metric tonne', 1000.0),
    'lb': ('Pound', KG_PER_LB),
    'st': ('Short ton (US, 2000 lb)', KG_PER_SHORT_TON),
    'lt': ('Long ton (UK, 2240 lb)', 1016.0469088),
    'q': ('Quintal (100 kg)', 100.0),
    'b60': ('Coffee bag, 60 kg', 60.0),
    'b69': ('Coffee bag, 69 kg', 69.0),
    'b64': ('Cocoa bag, 64 kg', 64.0),
    'b50': ('Bag, 50 kg', 50.0),
    'b25': ('Bag, 25 kg', 25.0),
    'bb': ('Big bag, 1000 kg', 1000.0),
    'd200': ('Drum, 200 kg net', 200.0),
}


def _kgPer(unit):
    try:
        return MASS_UNITS[unit][1]
    except KeyError:
        raise ValueError(f"Unknown mass unit {unit!r}. Use one of {sorted(MASS_UNITS)}.") from None


def convertMass(qty, fromUnit, toUnit):
    """Convert a quantity between mass units.

    Parameters
    ----------
    qty : float
        Quantity in fromUnit.
    fromUnit : str
        Key of MASS_UNITS.
    toUnit : str
        Key of MASS_UNITS.

    Returns
    -------
    dict with keys: value (in toUnit), kg, t, lb, shortTons.

    Examples
    --------
    >>> from sipQuant.physical import units
    >>> units.convertMass(250, 'b60', 't')['value']
    15.0
    """
    kg = qty * _kgPer(fromUnit)
    return {
        'value': kg / _kgPer(toUnit),
        'kg': kg,
        't': kg / 1000.0,
        'lb': kg / KG_PER_LB,
        'shortTons': kg / KG_PER_SHORT_TON,
    }


def restatePrice(price, fromUnit, toUnit, qty=0.0):
    """Restate a price quoted per one unit into other units.

    Parameters
    ----------
    price : float
        Price per one fromUnit.
    fromUnit : str
        Unit the price is quoted in (key of MASS_UNITS).
    toUnit : str
        Target unit (key of MASS_UNITS).
    qty : float, optional
        Quantity in fromUnit, used for value.

    Returns
    -------
    dict with keys: perKg, perTonne, perLb, perUnit (per toUnit), value
    (price times qty, in the price currency).

    Examples
    --------
    >>> from sipQuant.physical import units
    >>> units.restatePrice(1.80, 'lb', 't')['perTonne']
    3968.32...
    """
    perKg = price / _kgPer(fromUnit)
    return {
        'perKg': perKg,
        'perTonne': perKg * 1000.0,
        'perLb': perKg * KG_PER_LB,
        'perUnit': perKg * _kgPer(toUnit),
        'value': perKg * qty * _kgPer(fromUnit),
    }
