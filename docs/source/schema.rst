schema: Validated inputs
========================

``sq.schema`` is the data contract shared by every area. Each constructor
checks its inputs and returns a plain dict with a ``'type'`` key, so objects
serialise to JSON and pass between modules without wrapper classes.
``sq.data.fetch`` returns a ``PriceSeries``, ``sq.index`` consumes
``TradeRecord`` and ``IndexSpec``, and ``sq.trading.book`` aggregates
``OTCPosition``.

``validate(obj)`` runs the checks for any schema object and returns a list of
error strings. An empty list means the object is valid. Constructors raise
``ValueError`` on inputs that cannot form an object at all (for example
mismatched lengths).

.. code-block:: python

   import numpy as np
   import sipQuant as sq

   trade = sq.schema.TradeRecord(
       date='2026-03-14', price=187.50, volume=500.0,
       grade='premium_bale_14pct_moisture',
       origin='lethbridge_ab', destination='red_deer_ab',
       counterpartyId='CP_ANON_004',
   )
   assert sq.schema.validate(trade) == []

PriceSeries
-----------

``PriceSeries(dates, values, source, market, grade=None)`` holds an evenly
spaced series: daily settlements, weekly broker quotes, a published index.

.. code-block:: python

   ps = sq.schema.PriceSeries(
       dates=np.array(['2026-01-06', '2026-01-13', '2026-01-20'], dtype='datetime64[D]'),
       values=np.array([182.0, 184.5, 183.0]),
       source='broker_prairie_ag', market='alberta_hay_premium',
       grade='premium_bale_14pct_moisture',
   )
   print(ps['n'], sq.schema.validate(ps))

SparsePriceSeries
-----------------

``SparsePriceSeries(dates, values, source, market, maxGapDays=None)`` holds
irregular observations. Dates must be non decreasing. With ``maxGapDays`` set,
gaps longer than the threshold are flagged in ``gapFlags``.

.. code-block:: python

   sparse = sq.schema.SparsePriceSeries(
       dates=np.array(['2026-01-06', '2026-02-17', '2026-02-24'], dtype='datetime64[D]'),
       values=np.array([95.0, 99.0, 98.5]),
       source='field_survey', market='sask_straw', maxGapDays=14,
   )
   print(sparse['gapFlags'])

TradeRecord
-----------

``TradeRecord(date, price, volume, grade, origin, destination,
counterpartyId)`` is one executed physical trade. Price and volume must be
positive. Counterparty ids should be anonymised before they enter the
library.

QuoteSheet
----------

``QuoteSheet(date, bid, ask, mid, source, market, grade, tenor)`` is one
dealer or broker quote. ``bid`` and ``ask`` may be ``None`` for a one sided
quote; when both are given, ``bid`` cannot exceed ``ask``. ``tenor`` is in
years (``0.25`` for three months).

.. code-block:: python

   quote = sq.schema.QuoteSheet('2026-03-14', 181.0, 186.0, 183.5,
                                'broker_prairie_ag', 'alberta_hay_premium',
                                'premium_bale_14pct_moisture', 1 / 12)
   print(sq.schema.validate(quote))

ForwardCurve
------------

``ForwardCurve(tenors, prices, baseDate, market, methodology='linear')`` is a
term structure. Tenors are year fractions and must increase.

.. code-block:: python

   curve = sq.schema.ForwardCurve(
       tenors=np.array([0.25, 0.5, 1.0]), prices=np.array([184.0, 187.0, 192.0]),
       baseDate='2026-03-14', market='alberta_hay_premium',
   )

OTCPosition
-----------

``OTCPosition(instrumentType, direction, notional, strikeOrFixed, expiry,
counterpartyId, greeks=None)`` is one book position. ``direction`` is one of
``'buy'``, ``'sell'``, ``'pay_fixed'``, ``'receive_fixed'``, ``'long'`` or
``'short'``. Greeks default to zero; take them from the pricing functions.

.. code-block:: python

   greeks = sq.trading.otc.collar(S=190, capStrike=210, floorStrike=170,
                                  T=0.5, r=0.045, sigma=0.25)['greeks']
   pos = sq.schema.OTCPosition('collar', 'long', 1000.0, 190.0,
                               '2026-09-30', 'CP_A', greeks=greeks)
   print(sq.schema.validate(pos))

IndexSpec
---------

``IndexSpec(name, version, constituents, weightsMethod, rollRule,
effectiveDate)`` defines an index for :doc:`index_module`. ``constituents``
lists the grades that count toward the index. ``weightsMethod`` is one of
``'equal'``, ``'volume'``, ``'liquidity'`` or ``'custom'``.

.. code-block:: python

   spec = sq.schema.IndexSpec(
       name='AB_PREMIUM_HAY', version='1.0',
       constituents=['premium_bale_14pct_moisture'],
       weightsMethod='volume', rollRule='monthly', effectiveDate='2026-01-01',
   )
   print(sq.schema.validate(spec))

API
---

.. automodule:: sipQuant.schema.series

.. automodule:: sipQuant.schema.market

.. automodule:: sipQuant.schema.contracts

.. automodule:: sipQuant.schema.validation
