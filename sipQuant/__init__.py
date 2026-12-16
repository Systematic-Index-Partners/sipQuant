"""
sipQuant: the Python toolkit for SIP Global benchmark data.

SIP Global (Systematic Index Partners Ltd.) publishes the reference prices for
physical specialty commodities. sipQuant pulls every SIP Index from the API as
a typed series and carries it through pricing, structured products, risk,
portfolio construction and physical trade logistics. Pure NumPy and the
Python standard library.

Areas
-----
data      : SIP Global REST API client: index catalog and price history.
desk      : Prepare orders, bids, tenders and data purchases for a human to confirm.
schema    : Validated data containers (PriceSeries, ForwardCurve, TradeRecord, ...).
pricing   : Options, curve bootstrapping and structured products.
risk      : VaR, CVaR, component VaR, stress tests, drawdown and ratios.
portfolio : Mean-variance, HRP, risk parity and Black-Litterman.
trading   : OTC instruments, dealer book, liquidity and order vocabulary.
quant     : Econometrics, state space, factors, ML, fitting, distributions,
            simulation and dimensionality reduction.
physical  : Commodity pricing, units, containers, landed cost, Incoterms,
            HS codes and the spec catalog.
index     : Index construction, calculation, audit trail and methodology.

Every 1.x module path stays importable, so ``sq.options``,
``import sipQuant.otc`` and ``from sipQuant.commodity import x`` keep working.

Examples
--------
>>> import numpy as np
>>> import sipQuant as sq
>>> ps = sq.data.fetch('US_VAN_TL', start='2020-01-01')
>>> r = np.diff(np.log(ps['values']))
>>> sq.risk.var(r, alpha=0.05, method='historical')
>>> sq.pricing.structured.threeWayCollar(S=250, putBuyStrike=240, putSellStrike=215,
...                                      callSellStrike=280, T=0.5, r=0.04, sigma=0.3)
"""

import sys

from . import schema
from . import pricing
from . import risk
from . import portfolio
from . import trading
from . import quant
from . import physical
from . import index
from . import data
from . import desk

_LEGACY = {
    'options': pricing.options,
    'bootstrap': pricing.bootstrap,
    'otc': trading.otc,
    'book': trading.book,
    'liquidity': trading.liquidity,
    'econometrics': quant.econometrics,
    'statespace': quant.statespace,
    'factor': quant.factor,
    'ml': quant.ml,
    'fit': quant.fit,
    'distributions': quant.distributions,
    'sim': quant.sim,
    'dimension': quant.dimension,
    'commodity': physical.commodity,
}

for _name, _module in _LEGACY.items():
    sys.modules[f"{__name__}.{_name}"] = _module
    globals()[_name] = _module
del _name, _module

__version__ = '2.1.0'
__author__ = 'SIP Global (Systematic Index Partners Ltd.)'
__license__ = 'Apache-2.0'
