sipQuant
========

**Quantitative library for physically settled commodity markets.**

sipQuant is the official Python client for SIP Global benchmark data, published
by SIP Global (Systematic Index Partners Ltd.). It pulls any SIP Index
(daily, history from June 1988) as a typed
series. It covers the full workflow of a physical commodity desk:
pulling index data, pricing options and OTC structures, measuring risk,
building portfolios, running econometrics, and handling the physical side of
a trade (units, containers, landed cost, Incoterms, HS codes and the spec
catalog). Every tool on https://sipglobally.com is available here in code.

The library depends on NumPy and the Python standard library only.

.. code-block:: python

   import sipQuant as sq

   call = sq.pricing.options.blackScholes(S=190, K=200, T=0.5, r=0.045, sigma=0.25)
   cost = sq.physical.landed.landedCost(price=2400, qty=20, freight=1800, dutyPct=5)
   load = sq.physical.containers.loadContainer(120, 100, 120, 600, '40hc')

Install with ``pip install sipQuant``.

Areas
-----

=============  =================================================================
Area           Contents
=============  =================================================================
``data``       SIP Global REST API client (API key required)
``desk``       Prepare orders, bids, tenders and data purchases for a human to confirm
``schema``     Validated input containers shared by every module
``pricing``    Options, curve bootstrapping and structured products
``risk``       VaR, CVaR, drawdown, ratios and tail estimators
``portfolio``  Mean variance, max Sharpe, HRP, risk parity, Black Litterman
``trading``    OTC instruments, dealer book, liquidity, order vocabulary
``quant``      Econometrics, state space, factors, ML, fitting, copulas,
               simulation, dimensionality reduction
``physical``   Commodity pricing, units, containers, landed cost, Incoterms,
               HS codes, spec catalog
``index``      Index calculation, audit trail, restatement, roll schedule
=============  =================================================================

.. toctree::
   :maxdepth: 2
   :caption: Guide

   getting_started

.. toctree::
   :maxdepth: 2
   :caption: Areas

   data
   desk
   schema
   pricing
   risk
   portfolio
   trading
   quant
   physical
   index_module
   mcp

.. toctree::
   :maxdepth: 1
   :caption: Reference

   api

Compatibility
-------------

Version 2.0 groups modules into areas, and every 1.x path still resolves:
``sq.options`` is ``sq.pricing.options``, ``import sipQuant.otc`` gives
``sipQuant.trading.otc`` and ``from sipQuant.commodity import seasonality``
imports from ``sipQuant.physical.commodity``.

=================  ===============================
1.x path           2.0 path
=================  ===============================
``options``        ``pricing.options``
``bootstrap``      ``pricing.bootstrap``
``otc``            ``trading.otc``
``book``           ``trading.book``
``liquidity``      ``trading.liquidity``
``econometrics``   ``quant.econometrics``
``statespace``     ``quant.statespace``
``factor``         ``quant.factor``
``ml``             ``quant.ml``
``fit``            ``quant.fit``
``distributions``  ``quant.distributions``
``sim``            ``quant.sim``
``dimension``      ``quant.dimension``
``commodity``      ``physical.commodity``
=================  ===============================

Plans
-----

=============  ============================  =====================
Plan           Price                         Rate limit
=============  ============================  =====================
Individual     $6,000 per year ($600/month)  60 requests/minute
Enterprise     By contract                   1,200 requests/minute
=============  ============================  =====================

A key is always required. Details at https://sipglobally.com/data/.

License
-------

Apache-2.0. Copyright 2026 Systematic Index Partners Ltd. (SIP Global,
Calgary), https://sipglobally.com. Contact: packages@sipglobally.com.
