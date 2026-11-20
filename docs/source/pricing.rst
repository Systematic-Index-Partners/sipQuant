pricing: Options and curves
===========================

``sq.pricing`` has three modules. ``pricing.options`` prices European,
American, spread, barrier, Asian and Monte Carlo options. ``pricing.bootstrap``
builds forward, discount, zero, spread and volatility curves.
``pricing.structured`` prices commodity hedges: collars, participating
forwards, collared swaps, knock-out forwards and accumulators. Rates, dividend or
carry yields (``q``) and volatilities are decimals; ``T`` and tenors are in
years.

.. code-block:: python

   import numpy as np
   import sipQuant as sq

   opt = sq.pricing.options
   crv = sq.pricing.bootstrap
   st = sq.pricing.structured

options
-------

Closed form and lattice prices return ``price`` with Greeks. ``optType`` is
``'call'`` or ``'put'``.

.. code-block:: python

   bs = opt.blackScholes(S=190, K=200, T=0.5, r=0.045, sigma=0.25)
   am = opt.binomial(S=190, K=200, T=0.5, r=0.045, sigma=0.25, optType='put', american=True)
   tri = opt.trinomial(S=190, K=200, T=0.5, r=0.045, sigma=0.25)
   print(round(bs['price'], 4), round(am['price'], 4), round(tri['price'], 4))

   iv = opt.impliedVol(bs['price'], S=190, K=200, T=0.5, r=0.045)
   print(round(iv, 4))

``spread`` prices an option on ``S1 - S2`` (Kirk's approximation) and returns
the price with Greeks to each leg. ``barrier`` takes ``barrierLevel`` and
``barrierType`` (for example ``'down-and-out'``). ``asian`` uses
``avgType='geometric'`` (closed form) or ``'arithmetic'``. ``monteCarlo``
prices a vanilla by simulation and reports ``stderr``.

.. code-block:: python

   sp = opt.spread(S1=210, S2=190, K=15, T=0.5, r=0.045, sigma1=0.25, sigma2=0.22, rho=0.7)
   ko = opt.barrier(S=190, K=200, T=0.5, r=0.045, sigma=0.25, barrierLevel=170)
   asn = opt.asian(S=190, K=200, T=0.5, r=0.045, sigma=0.25)
   mc = opt.monteCarlo(S=190, K=200, T=0.5, r=0.045, sigma=0.25, nSims=20000, seed=1)
   print(round(sp['price'], 4), round(ko['price'], 4), round(asn['price'], 4))
   print(round(mc['price'], 4), round(mc['stderr'], 4))

bootstrap
---------

``forwardCurve(spotPrice, tenors, rates, storageCosts=None,
convenienceYields=None)`` builds cost of carry forwards.
``convenienceYieldCurve`` backs the implied yield out of observed forwards.

.. code-block:: python

   tenors = np.array([0.25, 0.5, 1.0, 2.0])
   rates = np.array([0.042, 0.043, 0.045, 0.047])

   fwd = crv.forwardCurve(190.0, tenors, rates, storageCosts=np.full(4, 0.02))
   print(np.round(fwd['forwards'], 2))

   cy = crv.convenienceYieldCurve(190.0, np.array([191.5, 193.0, 195.0, 199.0]), tenors, rates)
   print(np.round(cy['convenienceYields'], 4))

``discountCurve(tenors, rates, method='linear')`` returns ``discountFactors``
and ``zeroRates``. ``bootstrapZeroCurve(maturities, couponRates)`` strips par
coupons into zero rates. ``spreadCurve(baseRates, spreadBps, tenors)`` adds a
credit or basis spread.

.. code-block:: python

   dc = crv.discountCurve(tenors, rates)
   zc = crv.bootstrapZeroCurve(np.array([1.0, 2.0, 3.0]), np.array([0.040, 0.042, 0.045]))
   sc = crv.spreadCurve(rates, np.array([120.0, 125.0, 135.0, 150.0]), tenors)
   print(np.round(dc['discountFactors'], 4), np.round(zc['zeroRates'], 4))

``volSurface(strikes, tenors, vols)`` stores a grid with one row of vols per
tenor; ``interpVol(surface, strike, tenor)`` interpolates it.

.. code-block:: python

   surface = crv.volSurface(np.array([170.0, 190.0, 210.0]), np.array([0.25, 0.5]),
                            np.array([[0.30, 0.25, 0.27], [0.29, 0.24, 0.26]]))
   print(crv.interpVol(surface, 195.0, 0.4))

structured
----------

Each function returns a dict with ``price`` and supporting fields.
``threeWayCollar`` (buy a put, sell a lower put, sell a call),
``participatingForward`` and ``collaredSwap`` are closed form (Black 76).
``knockOutForward`` and ``accumulator`` are simulated, so they take ``nSims``
and ``seed`` and report ``stdErr`` and ``knockoutProb``.

.. code-block:: python

   twc = st.threeWayCollar(S=250, putBuyStrike=240, putSellStrike=215,
                           callSellStrike=280, T=0.5, r=0.04, sigma=0.3)
   pf = st.participatingForward(F=250, K=240, T=0.5, r=0.04, sigma=0.3, participation=0.5)
   cs = st.collaredSwap(250, np.array([252.0, 255.0, 258.0, 260.0]), 1000,
                        np.array([0.25, 0.5, 0.75, 1.0]), 0.04, 0.3, cap=280, floor=230)
   kof = st.knockOutForward(F=250, K=240, barrier=300, T=0.5, r=0.04, sigma=0.3, seed=1)
   acc = st.accumulator(S=250, K=230, knockOut=270, T=0.5, r=0.04, sigma=0.3,
                        qtyPerFix=100, nFixings=26, seed=7)
   print(round(twc['price'], 3), round(pf['zeroCostStrike'], 2), round(cs['swapNpv'], 0))
   print(round(kof['knockoutProb'], 3), round(acc['expectedQuantity'], 0))

API
---

.. automodule:: sipQuant.pricing.options.vanilla

.. automodule:: sipQuant.pricing.options.lattice

.. automodule:: sipQuant.pricing.options.exotics

.. automodule:: sipQuant.pricing.options.montecarlo

.. automodule:: sipQuant.pricing.bootstrap.curves

.. automodule:: sipQuant.pricing.bootstrap.surface

.. automodule:: sipQuant.pricing.structured.collars

.. automodule:: sipQuant.pricing.structured.montecarlo
