index: Index calculation and audit
==================================

``sq.index`` turns validated trades into an index value and keeps the record
needed to reproduce, audit and restate it. Inputs are ``TradeRecord`` and
``IndexSpec`` objects from :doc:`schema`.

The audit trail, restatement record and versioned methodology support the
documentation and transparency expected of a benchmark administrator. They
are building blocks, not a compliance programme: how they map to a given
regulatory framework is a decision for the administrator.

.. code-block:: python

   import datetime
   import numpy as np
   import sipQuant as sq

   trades = [
       sq.schema.TradeRecord('2026-03-02', 182.0, 400.0, 'premium_bale_14pct_moisture', 'lethbridge_ab', 'red_deer_ab', 'CP_A'),
       sq.schema.TradeRecord('2026-03-09', 185.5, 250.0, 'premium_bale_14pct_moisture', 'lethbridge_ab', 'calgary_ab', 'CP_B'),
       sq.schema.TradeRecord('2026-03-16', 184.0, 600.0, 'premium_bale_14pct_moisture', 'taber_ab', 'red_deer_ab', 'CP_C'),
       sq.schema.TradeRecord('2026-03-11', 141.0, 300.0, 'feed_grade', 'taber_ab', 'red_deer_ab', 'CP_D'),
   ]
   spec = sq.schema.IndexSpec(
       name='AB_HAY', version='1.0',
       constituents=['premium_bale_14pct_moisture', 'feed_grade'],
       weightsMethod='volume', rollRule='monthly', effectiveDate='2026-01-01',
   )

calculateIndex
--------------

``calculateIndex(tradeRecords, indexSpec, calculationDate)`` uses the trades
in the constituent grades dated on or before ``calculationDate`` and weights
them by ``weightsMethod``.

.. code-block:: python

   result = sq.index.calculateIndex(trades, spec, '2026-03-20')
   print(round(result['indexValue'], 2), result['nTrades'])

auditTrail
----------

``auditTrail(calculationResults, indexSpec)`` returns a record with
``timestamp``, ``indexName``, ``version``, ``calculationDate``,
``indexValue``, ``constituentDetail``, ``dataSourcesUsed``,
``methodologyVersion`` and ``checksum``. The checksum is the SHA-256 hex digest of
the index value joined with the methodology version.

.. code-block:: python

   audit = sq.index.auditTrail(result, spec)
   print(audit['indexName'], audit['methodologyVersion'], audit['checksum'])

restatement
-----------

``restatement(originalRecord, correctedValue, reason, analystId)`` records a
correction against a published value. It returns ``originalValue``,
``correctedValue``, ``delta``, ``reason``, ``analystId``, ``timestamp`` and
``restatementId``.

.. code-block:: python

   fix = sq.index.restatement(audit, correctedValue=183.10,
                              reason='Late trade report', analystId='analyst_01')
   print(round(fix['delta'], 2), fix['restatementId'])

rollSchedule
------------

``rollSchedule(indexSpec, startDate, endDate, step='monthly')`` takes integer
day ordinals (``datetime.date.toordinal()``) and returns ``rollDates``,
``nRolls`` and ``step``. ``step`` is ``'weekly'``, ``'monthly'`` or
``'quarterly'``.

.. code-block:: python

   start = datetime.date(2026, 1, 1).toordinal()
   end = datetime.date(2026, 12, 31).toordinal()
   rolls = sq.index.rollSchedule(spec, start, end, step='quarterly')
   print(rolls['nRolls'], [datetime.date.fromordinal(d) for d in rolls['rollDates']])

proxyRegression
---------------

``proxyRegression(targetSeries, proxySeries, method='ols')`` fits the target
on a proxy so missing index values can be estimated. ``method='huber'``
downweights outliers. It returns ``coefficients``, ``intercept``,
``rSquared``, ``predictedValues`` and ``residuals``.

.. code-block:: python

   rng = np.random.default_rng(3)
   proxy = 150 + np.cumsum(rng.normal(0, 1.5, 104))
   target = 12 + 1.1 * proxy + rng.normal(0, 2.0, 104)

   fit = sq.index.proxyRegression(target, proxy, method='huber')
   print(fit['coefficients'], round(fit['intercept'], 2), round(fit['rSquared'], 3))

backtestIndex
-------------

``backtestIndex(tradeRecords, indexSpec, dates)`` runs ``calculateIndex`` on
each date and returns ``dates``, ``indexValues``, ``returns``, ``volatility``
and ``maxDrawdown``.

.. code-block:: python

   days = np.arange(np.datetime64('2026-01-05'), np.datetime64('2026-06-29'), 7)
   prices = 180 + np.cumsum(rng.normal(0, 1.2, days.size))
   history = [sq.schema.TradeRecord(str(d), float(p), 300.0, 'premium_bale_14pct_moisture',
                                    'lethbridge_ab', 'red_deer_ab', 'CP_A')
              for d, p in zip(days, prices)]

   dates = [str(d) for d in days[4::4]]
   bt = sq.index.backtestIndex(history, spec, dates)
   print(np.round(bt['indexValues'], 2), round(bt['maxDrawdown'], 4))

API
---

.. automodule:: sipQuant.index.calculation

.. automodule:: sipQuant.index.audit

.. automodule:: sipQuant.index.proxy
