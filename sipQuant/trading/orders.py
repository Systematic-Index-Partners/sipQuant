"""Order vocabulary for bids and offers: enums, units and Incoterms bundled from the market schema."""

import json
import re
from pathlib import Path

_SCHEMA = json.loads((Path(__file__).parent / 'order_schema.json').read_text(encoding='utf-8'))

ENUMS = _SCHEMA['enums']
MAX = _SCHEMA['max']
MASS = tuple(_SCHEMA['mass'])
ORIGIN_TERMS = tuple(_SCHEMA['originTerms'])
SEA_TERMS = tuple(_SCHEMA['seaTerms'])

UNIT_CODES = {'MT': 'TNE', 'kg': 'KGM', 'lb': 'LBR', 'carat': 'CTM', 'piece': 'H87',
              'L': 'LTR', 'm3': 'MTQ', 'sq_ft': 'FTK', 'unit': 'C62'}

UNIT_ALIASES = {
    'kg': 'kg', 'kilogram': 'kg', 'per kg': 'kg', 'mt': 'MT', 'metric ton': 'MT', 'tonne': 'MT', 't': 'MT',
    'carat': 'carat', 'per carat': 'carat', 'liter': 'L', 'litre': 'L', 'cubic meter': 'm3', 'sq ft': 'sq_ft',
    'bale': 'bale', 'skin': 'skin', 'lb': 'lb', 'unit': 'unit',
}


def values(key):
    """Allowed values of one enum, in display order."""
    return [o['value'] for o in ENUMS[key]]


def label(key, value):
    """Display label for an enum value. Unknown values are returned unchanged.

    Examples
    --------
    >>> from sipQuant.trading import orders
    >>> orders.label('incoterm', 'FOB')
    'FOB, Free On Board'
    """
    return next((o['label'] for o in ENUMS[key] if o['value'] == value), None) or value


def valid(key, value):
    """True when a value is allowed for an enum."""
    return any(o['value'] == value for o in ENUMS[key])


def normUnit(unit):
    """Normalise a free-text unit to an order unit.

    Falls back to 'MT' when nothing matches, as the site does.

    Examples
    --------
    >>> from sipQuant.trading import orders
    >>> orders.normUnit('Per kg')
    'kg'
    """
    u = str(unit or '').lower().strip()
    if u in UNIT_ALIASES:
        return UNIT_ALIASES[u]
    head = re.split(r'\s|\(', u)[0]
    return UNIT_ALIASES.get(head) or ('piece' if head.startswith('piece') else 'MT')


def unitsFor(unit):
    """Units an order on a market quoted in unit may use.

    Mass units convert between each other, so a mass market accepts any of
    MASS. Any other unit accepts only itself.
    """
    base = normUnit(unit)
    return list(MASS) if base in MASS else [base]
