Getting started
===============

Install
-------

.. code-block:: bash

   pip install sipQuant

Python 3.10 or later and NumPy are the only requirements.

Conventions
-----------

* Functions are camelCase (``blackScholes``, ``landedCost``).
* Results are plain dicts of floats and NumPy arrays, so they print, serialise
  and compose without wrapper classes.
* Inputs that describe market data (series, trades, curves, positions) are
  built with ``sq.schema`` and checked with ``sq.schema.validate``.
* Rates and volatilities are decimals (``0.045`` is 4.5%). Duty, VAT and loss
  inputs on the physical tools are percents, as on the website.

Fetch data

A SIP Global API key is required. Set ``SIP_API_KEY`` or pass ``key=``;
without one, ``sq.data`` raises ``SIPAPIError(401)``. Plans and keys are at
https://sipglobally.com/data/.

.. code-block:: python

   import numpy as np
   import sipQuant as sq

   for row in sq.data.catalog():
       print(row['symbol'], row['name'], row['frequency'])

   series = sq.data.fetch('US_VAN_TL', start='2024-01-01')
   returns = np.diff(np.log(series['values']))

Price a structure
-----------------

.. code-block:: python

   call = sq.pricing.options.blackScholes(S=190, K=200, T=0.5, r=0.045, sigma=0.25)
   print(round(call['price'], 2), round(call['delta'], 3))

   collar = sq.trading.otc.collar(S=190, capStrike=210, floorStrike=170,
                                  T=0.5, r=0.045, sigma=0.25, notional=1000)

Measure risk
------------

.. code-block:: python

   rng = np.random.default_rng(7)
   returns = rng.normal(0.0002, 0.012, 750)

   print(sq.risk.var(returns, alpha=0.05)['var'])
   print(sq.risk.cvar(returns, alpha=0.05)['cvar'])
   print(sq.risk.maxDrawdown(np.cumprod(1 + returns))['maxDrawdown'])

A physical trade
----------------

The physical tools are the ones on https://sipglobally.com/tools/.

.. code-block:: python

   load = sq.physical.containers.loadContainer(120, 100, 120, 600, '40hc')
   print(load['units'], load['limit'])

   tonnes = load['netKg'] / 1000
   cost = sq.physical.landed.landedCost(price=240, qty=tonnes, freight=2800,
                                        insurance=60, dutyPct=0, vatPct=5)
   print(round(cost['perUnit'], 2), round(cost['upliftPct'], 1))

   print(sq.physical.units.restatePrice(240, 't', 'lb')['perUnit'])
   print(sq.physical.incoterms.namedPlace('CIF'))
   print(sq.physical.hs.lookup('ABACA')['heading'])

From trades to an index
-----------------------

.. code-block:: python

   trades = [
       sq.schema.TradeRecord('2026-03-10', 182.0, 400.0, 'premium', 'lethbridge_ab', 'red_deer_ab', 'CP_A'),
       sq.schema.TradeRecord('2026-03-12', 185.5, 250.0, 'premium', 'lethbridge_ab', 'calgary_ab', 'CP_B'),
       sq.schema.TradeRecord('2026-03-13', 184.0, 600.0, 'premium', 'taber_ab', 'red_deer_ab', 'CP_C'),
   ]
   assert all(sq.schema.validate(t) == [] for t in trades)

   spec = sq.schema.IndexSpec(
       name='AB_PREMIUM_HAY', version='1.0', constituents=['premium'],
       weightsMethod='volume', rollRule='monthly', effectiveDate='2026-01-01',
   )
   result = sq.index.calculateIndex(trades, spec, '2026-03-14')
   audit = sq.index.auditTrail(result, spec)
   print(round(result['indexValue'], 2), result['nTrades'], audit['checksum'])

Next steps
----------

Each area has its own page with worked examples, and :doc:`api` lists every
function with its full docstring.
