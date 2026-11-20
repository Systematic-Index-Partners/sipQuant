data: SIP Global API client
===========================

``sq.data`` downloads published SIP Global index histories straight into
``sq.schema.PriceSeries`` objects, so they pass directly into every other
area. It uses the standard library for HTTP.

Access
------

A SIP Global API key is always required. Pass ``key=`` or set ``SIP_API_KEY``;
the key is sent as ``Authorization: Bearer <key>``. With no key, ``sq.data``
raises ``SIPAPIError(401)`` locally and sends no request. SIP Indices are
published daily, with history from June 1988; ``sq.data.catalog()`` lists the
indices your key can access. Plans and keys are at https://sipglobally.com/data/.

.. code-block:: bash

   export SIP_API_KEY=YOUR_KEY

.. code-block:: python

   import numpy as np
   import sipQuant as sq

   symbols = [row['symbol'] for row in sq.data.catalog()]
   series = sq.data.fetch('US_VAN_TL', start='2024-01-01')
   series = sq.data.fetch('US_VAN_TL', key='YOUR_KEY')

Plans
-----

=============  ============================  =====================
Plan           Price                         Rate limit
=============  ============================  =====================
Individual     $6,000 per year ($600/month)  60 requests/minute
Enterprise     By contract                   1,200 requests/minute
=============  ============================  =====================

Endpoint
--------

The base URL is ``https://api.sipglobally.com/v1``. Set ``SIP_API_URL`` to
point the client elsewhere (a proxy, or a local mock in tests).

===========================  =================================================
Request                      Purpose
===========================  =================================================
``GET /indices``             The index catalog
``GET /indices/{symbol}``    One index history. Query parameters ``start``,
                             ``end`` (``YYYY-MM-DD``) and ``format``
                             (``json`` or ``csv``). sipQuant requests ``json``.
===========================  =================================================

catalog()
---------

``catalog(key=None)`` returns a list of dicts with keys ``symbol``, ``name``,
``currency``, ``unit``, ``frequency``, ``start`` and ``end``.

.. code-block:: python

   for row in sq.data.catalog():
       print(row['symbol'], row['currency'], row['unit'], row['start'], row['end'])

fetch()
-------

``fetch(symbol, start=None, end=None, key=None)`` returns a ``PriceSeries``
with ``dates`` as ``datetime64[D]``, ``values`` as ``float64``,
``source='SIP Global'`` and ``market=symbol``. Omitted bounds are not sent.
The symbol is URL quoted.

.. code-block:: python

   series = sq.data.fetch('US_VAN_TL', start='2024-01-01', end='2025-12-31')
   returns = np.diff(np.log(series['values']))
   print(sq.risk.var(returns, alpha=0.05)['var'])

Errors
------

Every error response carries a JSON body ``{"error": "message"}``. The client
raises ``SIPAPIError`` with ``status`` and ``message`` set from it. When the
body is missing or not JSON, a standard message for the status is used.

======  ================================================================
Status  Meaning
======  ================================================================
400     Bad request (for example a malformed date)
401     Missing or invalid API key
403     Symbol not included in your plan
404     Unknown symbol
429     Rate limited. ``retry_after`` holds the ``Retry-After`` seconds
======  ================================================================

.. code-block:: python

   import time

   def fetchWithRetry(symbol, **kwargs):
       try:
           return sq.data.fetch(symbol, **kwargs)
       except sq.data.SIPAPIError as e:
           if e.status != 429:
               raise
           time.sleep(e.retry_after or 1)
           return sq.data.fetch(symbol, **kwargs)

API
---

.. automodule:: sipQuant.data
