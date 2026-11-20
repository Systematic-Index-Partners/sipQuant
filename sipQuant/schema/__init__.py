"""Data contract layer: validated input containers accepted by pricing, risk and index functions.

Modules
-------
series      : PriceSeries, SparsePriceSeries.
market      : TradeRecord, QuoteSheet, ForwardCurve.
contracts   : OTCPosition, IndexSpec.
validation  : validate.
"""

from ._core import _VALID_TYPES, _VALID_DIRECTIONS, _VALID_WEIGHTS_METHODS
from .series import PriceSeries, SparsePriceSeries
from .market import TradeRecord, QuoteSheet, ForwardCurve
from .contracts import OTCPosition, IndexSpec
from .validation import validate

__all__ = [
    'PriceSeries', 'SparsePriceSeries',
    'TradeRecord', 'QuoteSheet', 'ForwardCurve',
    'OTCPosition', 'IndexSpec',
    'validate',
]
