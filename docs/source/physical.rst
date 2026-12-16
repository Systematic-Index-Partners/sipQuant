physical: The physical side of a trade
======================================

``sq.physical`` holds the tools that sit between a price and a shipment.
``physical.commodity`` prices basis, carry, grade and freight. The other
modules are the tools published at https://sipglobally.com/tools/, ported to
code with the same inputs and formulas: unit conversion, container loading,
landed cost, Incoterms, moisture settlement, laytime, HS codes and the spec catalog.

.. code-block:: python

   import numpy as np
   import sipQuant as sq

   ph = sq.physical

commodity
---------

.. code-block:: python

   cm = ph.commodity

   print(cm.basis(205.0, 200.0, market='lethbridge_ab', grade='premium'))
   print(cm.convenienceYield(200.0, 205.0, 0.5, 0.045)['convenienceYield'])
   print(cm.gradeAdjustment(200.0, {'protein': 0.03, 'moisture': -0.02})['adjustedPrice'])
   print(cm.transportDifferential(200.0, 25.0, 5.0, 1.0)['deliveredPrice'])

   curve = cm.localForwardCurve(200.0, np.array([0.25, 0.5, 1.0]), 0.045, 0.02)
   print(np.round(curve['forwards'], 2))

``seasonality(dates, values, period=52)`` splits a series into trend,
seasonal and residual parts.

.. code-block:: python

   weeks = np.arange(208)
   hay = 180 + 0.05 * weeks + 12 * np.sin(2 * np.pi * weeks / 52) + np.random.default_rng(2).normal(0, 2, 208)
   season = cm.seasonality(weeks, hay, period=52)
   print(np.round(season['seasonal'][:4], 2))

units
-----

The unit converter. Mass units are ``kg``, ``t`` (metric tonne), ``lb`` and
``short_ton``. ``convertMass`` converts a quantity; ``restatePrice`` restates
a price per unit into another unit. No currency conversion is applied.

.. code-block:: python

   print(ph.units.MASS_UNITS)
   print(ph.units.convertMass(20, 't', 'lb')['value'])
   print(ph.units.restatePrice(240, 't', 'lb'))

containers
----------

The container loading calculator. ``loadContainer(length, width, height,
grossKg, container='40hc')`` takes the unit (bale, pallet, carton) size in
centimetres and gross mass in kilograms, then reports how many units fit by
floor pattern and layers, whether volume or payload is the limit, and the
fill percentages. ``CONTAINERS`` holds inside dimensions in millimetres and
payload in kilograms for ``20gp``, ``40gp``, ``40hc``, ``20rf`` and
``40rh``; real boxes vary by builder, so check the carrier's figures.

.. code-block:: python

   print(ph.containers.CONTAINERS['40hc'])

   load = ph.containers.loadContainer(120, 100, 120, 600, container='40hc')
   print(load['units'], load['limit'], round(load['cubePct'], 1), round(load['payloadPct'], 1))

   bales = ph.containers.loadContainer(120, 50, 60, 450, container='40hc', maxLayers=3, lossPct=2)
   print(bales['units'], bales['netKg'])

landed
------

The landed cost calculator. Goods value plus origin charges is FOB; FOB plus
freight and insurance is CIF. Duty is charged on the customs value (``basis``
``'cif'`` or ``'fob'``), VAT on CIF plus duty, and destination charges are
added after tax. ``dutyPct`` and ``vatPct`` are percents you supply: sipQuant
ships no tariff schedule, and excise, anti dumping or countervailing duties,
port fees and quota rates are not modelled.

.. code-block:: python

   cost = ph.landed.landedCost(price=2400, qty=20, freight=1800, insurance=120,
                               destinationCharges=900, dutyPct=5, vatPct=0)
   print(cost['total'], cost['perUnit'], round(cost['upliftPct'], 2))

   fobBasis = ph.landed.landedCost(2400, 20, 1800, 120, 0, 900, 5, 0, basis='fob')
   print(fobBasis['duty'])

incoterms
---------

The Incoterms 2020 rules with their names, and the groups used by the order
forms: ``ORIGIN_TERMS`` (seller hands over in the origin country) and
``SEA_TERMS`` (sea and inland waterway only). ``namedPlace`` says what kind
of place a term names and on which side.

.. code-block:: python

   print(ph.incoterms.INCOTERMS['DAP'])
   print(ph.incoterms.isOriginTerm('FCA'), ph.incoterms.isSeaTerm('CIP'))
   print(ph.incoterms.namedPlace('FOB'), ph.incoterms.namedPlace('DDP'))

``costSplit`` gives the default cost and risk split by leg (loading, export
clearance, carriage, insurance, destination handling, import clearance, duty
and unloading) for a term, with ``riskAfter`` naming the last leg at the
seller's risk. It assumes the FCA named place is the seller's export terminal
and that the carriage contract carries destination terminal charges for CPT
and CIP but not for CFR and CIF. The sale contract and the carriage contract
govern.

.. code-block:: python

   split = ph.incoterms.costSplit('CIF')
   print(split['riskAfter'], split['sellerPays'], split['buyerPays'])

quality
-------

Settlement weight after moisture, foreign matter and shrink, as in the
moisture and shrink calculator. Moisture is restated to the contract basis
and capped at no credit unless ``creditDry``; foreign matter above the
allowance and then shrink are deducted from what remains. Quality premiums
and discounts are not modelled.

.. code-block:: python

   r = ph.quality.settleWeight(100, 16, 14, price=300, foreignPct=2.5,
                               foreignAllowPct=2, shrinkPct=0.5)
   print(r['settlementWeight'], r['deductionPct'], r['effectivePrice'])

laytime
-------

Allowed laytime is cargo over the rate per day. Used time is elapsed hours
less turn time and excepted time. Time over the allowance earns demurrage and
time saved earns despatch (default half the demurrage rate). Excepted time is
assumed to fall inside laytime and despatch is paid on all time saved.

.. code-block:: python

   r = ph.laytime.laytime(50000, 10000, 180, turnTimeHours=12, exceptedHours=24,
                          demurrageRate=18000)
   print(r['overHours'], r['demurrage'], r['net'])

hs
--

The HS code lookup for the commodities SIP covers, bundled with the package.
Each record carries the HS chapter and heading, packing, loading and contract
notes, regulatory notes and a link to the page on the website. Always confirm
the national tariff line with the importing customs authority.

.. code-block:: python

   print(ph.hs.classes()[:3])
   abaca = ph.hs.lookup('ABACA')
   print(abaca['name'], abaca['heading'], abaca['url'])
   print([r['name'] for r in ph.hs.search('hay')])

specs
-----

The spec catalog. ``commodities()`` is bundled. ``catalog()`` downloads the
full catalog of graded and located specs from https://sipglobally.com on
first use (set ``SIP_CATALOG_URL`` to override) and caches it; ``findSpecs``
and ``spec`` search it, or any list passed as ``entries``.

.. code-block:: python

   print(len(ph.specs.commodities()), ph.specs.commodities()[0])

   entries = [
       {'slug': 'abaca-m1-philippines', 'serial': 'FIBR-ABACA-M1-PH-ALB',
        'classCode': 'FIBR', 'className': 'Natural Fibres & Textiles',
        'commodityCode': 'ABACA', 'commodity': 'Abaca',
        'gradeCode': 'M1', 'gradeLabel': 'Grade M1 abaca fibre',
        'countryCode': 'PH', 'country': 'Philippines',
        'market': {'unit': 'kg', 'tenorClass': 'physical'}},
       {'slug': 'abaca-jk-philippines', 'serial': 'FIBR-ABACA-JK-PH-CAS',
        'classCode': 'FIBR', 'className': 'Natural Fibres & Textiles',
        'commodityCode': 'ABACA', 'commodity': 'Abaca',
        'gradeCode': 'JK', 'gradeLabel': 'Grade JK abaca fibre',
        'countryCode': 'PH', 'country': 'Philippines',
        'market': {'unit': 'kg', 'tenorClass': 'physical'}},
   ]
   print([e['serial'] for e in ph.specs.findSpecs(commodity='abaca', grade='JK', entries=entries)])
   print(ph.specs.spec('FIBR-ABACA-M1-PH-ALB', entries=entries)['slug'])

``tenors`` gives the tenor coverage for a spec or a tenor class: per
structure, the buckets in ``TENOR_BUCKETS`` that are quoted and those priced
on request.

.. code-block:: python

   print(ph.specs.TENOR_BUCKETS)
   for row in ph.specs.tenors(entries[0]):
       print(row['structure'], row['quoted'], row['onRequest'])

.. code-block:: python

   live = ph.specs.findSpecs(commodity='alfalfa', country='CA')

API
---

.. automodule:: sipQuant.physical.commodity

.. automodule:: sipQuant.physical.units

.. automodule:: sipQuant.physical.containers

.. automodule:: sipQuant.physical.landed

.. automodule:: sipQuant.physical.incoterms

.. automodule:: sipQuant.physical.quality

.. automodule:: sipQuant.physical.laytime

.. automodule:: sipQuant.physical.hs

.. automodule:: sipQuant.physical.specs
