"""Shared constants for schema validation."""

_VALID_TYPES = frozenset({
    'PriceSeries', 'SparsePriceSeries', 'TradeRecord',
    'QuoteSheet', 'ForwardCurve', 'OTCPosition', 'IndexSpec'
})

_VALID_DIRECTIONS = frozenset({
    'buy', 'sell', 'pay_fixed', 'receive_fixed', 'long', 'short'
})

_VALID_WEIGHTS_METHODS = frozenset({
    'equal', 'volume', 'liquidity', 'custom'
})
