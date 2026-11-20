risk: Market risk measures
==========================

``sq.risk`` (submodules ``var``, ``performance`` and ``tail``) measures the risk of a return series or a portfolio. Inputs are
arrays of periodic simple or log returns; outputs are dicts. Loss measures
(VaR, CVaR) are reported as positive numbers.

.. code-block:: python

   import numpy as np
   import sipQuant as sq

   rng = np.random.default_rng(11)
   returns = rng.standard_t(4, 1000) * 0.01
   market = 0.8 * returns + rng.normal(0, 0.006, 1000)

Value at risk and expected shortfall
------------------------------------

``var(returns, alpha=0.05, method='historical')`` supports ``'historical'``,
``'parametric'`` (normal) and ``'cornish_fisher'`` (skew and kurtosis
adjusted). ``cvar`` supports ``'historical'`` and ``'parametric'`` and returns
both ``var`` and ``cvar``.

.. code-block:: python

   for method in ('historical', 'parametric', 'cornish_fisher'):
       print(method, round(sq.risk.var(returns, 0.01, method)['var'], 4))

   es = sq.risk.cvar(returns, alpha=0.01)
   print(round(es['var'], 4), round(es['cvar'], 4))

Portfolio VaR
-------------

``portfolioVar(weights, returns)`` takes a ``(T, N)`` return matrix and
returns ``var``, ``cvar`` and the ``portfolioReturns`` series.

.. code-block:: python

   R = np.column_stack([returns, market, rng.normal(0, 0.008, 1000)])
   pv = sq.risk.portfolioVar(np.array([0.5, 0.3, 0.2]), R, alpha=0.05)
   print(round(pv['var'], 4), round(pv['cvar'], 4))

Component VaR and stress tests
------------------------------

``componentVar(weights, returns, alpha=0.05)`` splits the portfolio VaR into
``marginalVar``, ``componentVar`` and ``pctContribution`` per asset.
``stressTest(positions, shocks)`` applies scenario shocks (one row per
scenario, one column per position) and returns ``pnl``, ``worstPnl`` and
``worstScenario``.

.. code-block:: python

   cv = sq.risk.componentVar(np.array([0.5, 0.3, 0.2]), R, alpha=0.05)
   print(np.round(cv['pctContribution'], 3))

   st = sq.risk.stressTest(positions=[5e6, -2e6], shocks=[[-0.25, -0.20], [0.15, 0.10]])
   print(st['pnl'], st['worstScenario'])

Drawdown and ratios
-------------------

``maxDrawdown(prices)`` works on a price or wealth path and returns
``maxDrawdown``, ``drawdowns``, ``peakIdx`` and ``troughIdx``. ``sortino`` and
``calmar`` annualise with ``periodsPerYear`` (252 by default).

.. code-block:: python

   wealth = np.cumprod(1 + returns)
   dd = sq.risk.maxDrawdown(wealth)
   print(round(dd['maxDrawdown'], 4), dd['peakIdx'], dd['troughIdx'])

   print(round(sq.risk.sortino(returns)['sortino'], 3))
   print(round(sq.risk.calmar(returns)['calmar'], 3))

Volatility, beta and tracking error
-----------------------------------

``rollingVol(returns, window=21)`` returns an array. ``beta`` returns
``alpha``, ``beta`` and ``rSquared``. ``trackingError`` returns
``trackingError``, ``informationRatio`` and ``activeReturns``.

.. code-block:: python

   vol = sq.risk.rollingVol(returns, window=63)
   print(sq.risk.beta(returns, market)['beta'])
   print(sq.risk.trackingError(returns, market)['informationRatio'])

Tail index
----------

``hillEstimator(returns, threshold=None)`` estimates the tail index ``xi`` of
the loss tail from the exceedances over ``threshold`` (the 90th percentile of
losses by default).

.. code-block:: python

   tail = sq.risk.hillEstimator(returns)
   print(round(tail['xi'], 3), tail['nExceedances'])

API
---

.. automodule:: sipQuant.risk.var

.. automodule:: sipQuant.risk.performance

.. automodule:: sipQuant.risk.tail
