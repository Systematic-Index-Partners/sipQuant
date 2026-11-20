trading: OTC, book, liquidity and orders
========================================

``sq.trading`` covers the dealer side of a physical market: pricing OTC
structures (``trading.otc``), aggregating a book of positions
(``trading.book``), measuring liquidity and execution cost
(``trading.liquidity``) and the order vocabulary used on
https://sipglobally.com (``trading.orders``).

.. code-block:: python

   import numpy as np
   import sipQuant as sq

   otc = sq.trading.otc
   book = sq.trading.book
   liq = sq.trading.liquidity
   orders = sq.trading.orders

otc
---

``commoditySwap(fixedPrice, indexCurve, notional, schedule, r)`` values a
fixed for floating swap against a forward curve and returns ``npv``,
``fixedLegPV``, ``floatLegPV`` and ``greeks``. ``swaption`` prices the option
to enter that swap.

.. code-block:: python

   schedule = np.array([0.25, 0.5, 0.75, 1.0])
   curve = np.array([192.0, 194.0, 195.5, 197.0])

   swap = otc.commoditySwap(fixedPrice=193.0, indexCurve=curve, notional=1000,
                            schedule=schedule, r=0.045)
   swpt = otc.swaption(fixedPrice=195.0, indexCurve=curve, notional=1000,
                       schedule=schedule, r=0.045, sigma=0.25, T=0.25)
   print(round(swap['npv'], 2), round(swpt['price'], 2))

``asianSwap`` settles against the average of observed index prints.
``asianOption`` prices an arithmetic average option by simulation.

.. code-block:: python

   prints = np.array([190.5, 191.0, 193.2, 192.4, 194.0])
   aswap = otc.asianSwap(fixedPrice=191.0, indexPrices=prints, notional=1000, r=0.045, T=0.5)
   aopt = otc.asianOption(S=190, K=195, T=0.5, r=0.045, sigma=0.25, seed=1)
   print(round(aswap['averageIndex'], 2), round(aswap['npv'], 2), round(aopt['price'], 4))

``collar`` is a long floor and short cap. ``physicalForward`` discounts a
forward for delivery with storage and quality adjustments.

.. code-block:: python

   col = otc.collar(S=190, capStrike=210, floorStrike=170, T=0.5, r=0.045,
                    sigma=0.25, notional=1000)
   fwd = otc.physicalForward(F=195.0, deliveryTenor=0.5, r=0.045, storageCost=2.0,
                             qualityPremium=3.5, notional=1000)
   print(round(col['price'], 2), round(fwd['adjustedForward'], 2), round(fwd['pv'], 2))

book
----

A book is a list of ``sq.schema.OTCPosition`` objects with Greeks attached.

.. code-block:: python

   positions = [
       sq.schema.OTCPosition('collar', 'long', 1000.0, 190.0, '2026-09-30', 'CP_A',
                             greeks=col['greeks']),
       sq.schema.OTCPosition('swap', 'pay_fixed', 1000.0, 193.0, '2027-03-31', 'CP_B',
                             greeks=swap['greeks']),
   ]

   print(book.netGreeks(positions))
   print(book.hedgeRatios(positions, hedgeInstrumentDelta=1.0)['hedgeUnits'])
   print(book.bookSummary(positions)['totalNotional'])
   print(book.marginEstimate(positions)['totalMargin'])

``pnlAttribution`` splits a move into delta, gamma, vega and theta parts.
``priceMoves`` maps an underlying name (``'default'`` for all) to a price
change. ``scenarioShock`` revalues the book under named shocks.

.. code-block:: python

   pnl = book.pnlAttribution(positions, {'default': -4.0}, volMoves={'default': 0.03},
                             timeDecay=1 / 52)
   print(round(pnl['totalPnL'], 2))

   shocks = book.scenarioShock(positions, [
       {'name': 'drought', 'priceShock': 25.0, 'volShock': 0.10},
       {'name': 'glut', 'priceShock': -20.0, 'volShock': 0.05},
   ])
   print(shocks['scenarioResults'])

liquidity
---------

``liquidityAdjustedVar`` adds a spread cost scaled by traded volume to VaR.
``marketImpact(tradeSize, adv)`` estimates temporary and permanent impact
(``model='almgren-chriss'`` by default). ``optimalExecution`` returns an
Almgren Chriss schedule. ``thinMarketScore`` rates how thin a market is from
its trade records.

.. code-block:: python

   rng = np.random.default_rng(11)
   returns = rng.normal(0, 0.015, 250)
   volumes = rng.uniform(800, 2500, 250)

   print(liq.liquidityAdjustedVar(returns, volumes)['lvar'])
   print(liq.marketImpact(5000, 20000)['impactBps'])

   plan = liq.optimalExecution(10000, 5, 20000, 0.02)
   print(np.round(plan['schedule'], 1))

   trades = [sq.schema.TradeRecord(f'2026-03-{d:02d}', 180 + d * 0.4, 200.0 + 10 * d,
                                   'premium', 'lethbridge_ab', 'red_deer_ab', 'CP_A')
             for d in range(1, 21)]
   print(liq.thinMarketScore(trades)['score'])

``concentrationRisk(positions, volumes)`` compares position sizes with market
volume, and ``optimalLiquidation(position, adv, sigma, timeHorizon)`` sizes an
unwind.

.. code-block:: python

   print(liq.concentrationRisk(np.array([4000.0, 1500.0]), np.array([20000.0, 3000.0])))
   print(liq.optimalLiquidation(8000.0, 20000.0, 0.02, 5))

orders
------

``trading.orders`` holds the order vocabulary of the SIP Global marketplace:
the allowed values for each field, their labels, field length limits and unit
codes. Use it to build or check order payloads before sending them anywhere.

.. code-block:: python

   print(list(orders.ENUMS))
   print(orders.values('side'), orders.values('incoterm'))
   print(orders.label('incoterm', 'FOB'))
   print(orders.valid('side', 'bid'), orders.valid('side', 'buy'))

``normUnit`` maps loose unit text to a canonical unit and ``unitsFor`` lists
the units an order may use on a market quoted in a given unit: mass units
(``MASS``) convert between each other, anything else accepts only itself.
``UNIT_CODES`` maps units to UN/ECE Recommendation 20 codes. ``ORIGIN_TERMS``
and ``SEA_TERMS`` are the Incoterm groups.

.. code-block:: python

   print(orders.normUnit('Per kg'), orders.unitsFor('MT'), orders.unitsFor('carat'))
   print(orders.UNIT_CODES['MT'], orders.MAX['notes'])

API
---

.. automodule:: sipQuant.trading.otc.options

.. automodule:: sipQuant.trading.otc.swaps

.. automodule:: sipQuant.trading.book.analysis

.. automodule:: sipQuant.trading.book.greeks

.. automodule:: sipQuant.trading.liquidity.execution

.. automodule:: sipQuant.trading.liquidity.risk

.. automodule:: sipQuant.trading.orders
