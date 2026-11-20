quant: Statistics, models and simulation
========================================

``sq.quant`` is the research toolkit: econometric tests and robust
regression, state space models, factor models, tree and clustering models,
parameter fitting, copulas, path simulation and dimensionality reduction.
Every function takes NumPy arrays and returns a dict or an array.

.. code-block:: python

   import numpy as np
   import sipQuant as sq

   q = sq.quant
   rng = np.random.default_rng(5)

   X = rng.normal(size=(300, 2))
   y = 1.0 + X @ np.array([0.6, -0.4]) + rng.normal(0, 0.5, 300)
   prices = 190 * np.exp(np.cumsum(rng.normal(0, 0.012, 500)))
   returns = np.diff(np.log(prices))

econometrics
------------

``ols(y, X, addConst=True, robust=False, covType='HC3')`` returns
coefficients, standard errors, t and p values and fit statistics.
``huberRegression`` and ``theilSen`` are robust to outliers.

.. code-block:: python

   e = q.econometrics

   fit = e.ols(y, X, robust=True)
   print(np.round(fit['coefficients'], 3), round(fit['rSquared'], 3))
   print(np.round(e.huberRegression(y, X)['coefficients'], 3))
   print(np.round(e.theilSen(y, X[:, 0])['slopes'], 3))

Stationarity, causality and residual diagnostics each return a
``conclusion`` with the test statistic and p value.

.. code-block:: python

   driver = rng.normal(0, 0.012, 300)
   follower = np.r_[0.0, 0.5 * driver[:-1]] + rng.normal(0, 0.005, 300)
   print(e.adfTest(prices)['conclusion'], e.kpssTest(returns)['conclusion'])
   print(e.grangerCausality(follower, driver, maxLag=2)['conclusion'])
   print(e.breuschPaganTest(y, X)['pValue'], e.whiteTest(y, X)['pValue'])
   print(round(e.durbinWatson(fit['residuals']), 3), e.ljungBox(fit['residuals'], lags=5)['pValues'])

Structural breaks: ``chowTest`` at a known point, ``baiPerron`` for unknown
breaks and ``cusum`` for parameter stability. ``dieboldMariano`` compares two
forecasts by their errors, and ``madVol`` is a robust volatility estimate.

.. code-block:: python

   yBreak = y + np.where(np.arange(300) > 150, 1.5, 0.0)
   print(e.chowTest(yBreak, X, breakPoint=150)['conclusion'])
   print(e.baiPerron(yBreak, X, maxBreaks=2)['breakIndices'])
   print(e.cusum(yBreak, X)['conclusion'])
   print(e.dieboldMariano(rng.normal(0, 1, 100), rng.normal(0, 1.3, 100))['conclusion'])
   print(e.madVol(returns)['vol'])

statespace
----------

``fitLocalLevel(y)`` estimates a local level model by maximum likelihood and
returns the variances and the filter output. ``kalmanLocalLevel`` runs the
filter with given variances. ``partialPool`` shrinks noisy group estimates
toward a pooled mean, useful for thin regional markets.

.. code-block:: python

   s = q.statespace

   level = s.fitLocalLevel(prices[:200])
   print(round(level['sigmaEta2'], 4), np.round(level['sigmaEps2'], 4))

   kf = s.kalmanLocalLevel(prices[:200], sigmaEta2=1.0, sigmaEps2=4.0)
   print(np.round(kf['filteredState'][-3:], 2))

   pool = s.partialPool(np.array([182.0, 188.5, 176.0]), np.array([1.5, 4.0, 6.0]))
   print(np.round(pool['shrunkEstimates'], 2), round(pool['pooledMean'], 2))

factor
------

.. code-block:: python

   f = q.factor

   market = rng.normal(0.0003, 0.01, 500)
   asset = 0.0001 + 1.2 * market + rng.normal(0, 0.006, 500)
   panel = np.column_stack([asset, market + rng.normal(0, 0.004, 500), rng.normal(0, 0.01, 500)])

   print(round(f.capm(asset, market)['beta'], 3))
   print(np.round(f.rollingBeta(asset, market, window=120)['betas'][-3:], 3))
   print(np.round(f.pcaFactors(panel, nFactors=2)['explainedVariance'], 3))

ml
--

``regressionTree``, ``randomForest`` and ``gradientBoosting`` return a
``predict`` callable. ``kMeans`` clusters rows.

.. code-block:: python

   m = q.ml

   forest = m.randomForest(X, y, nTrees=20, seed=1)
   boost = m.gradientBoosting(X, y, nEstimators=20)
   tree = m.regressionTree(X, y, maxDepth=3)
   print(np.round(forest['predict'](X[:3]), 3), np.round(boost['predict'](X[:3]), 3))
   print(np.round(forest['featureImportances'], 3))

   clusters = m.kMeans(X, k=3, seed=1)
   print(np.bincount(clusters['labels']), round(clusters['inertia'], 2))

fit
---

Calibrate model parameters to data. ``dt`` defaults to one trading day
(1/252).

.. code-block:: python

   ft = q.fit

   print(ft.fitOU(np.log(prices)))
   print(ft.fitGarch(returns))
   print(ft.fitDistribution(returns, 't')['params'])
   print(ft.fitHeston(prices, maxIter=100)['kappa'])
   print(ft.fitCopula(X, 'gaussian')['param'])

distributions
-------------

Copula samplers return uniform marginals of shape ``(n, d)``. ``fitT``,
``fitNormal``, ``fitLognormal`` and ``fitGamma`` fit marginals, and
``tailDependence``, ``kendallTau`` and ``spearmanRho`` measure dependence.

.. code-block:: python

   d = q.distributions

   u = d.gaussianCopula(1000, rho=0.6, seed=1)
   ut = d.tCopula(1000, rho=0.6, df=4, seed=1)
   uc = d.claytonCopula(1000, theta=2.0, seed=1)
   ug = d.gumbelCopula(1000, theta=2.0, seed=1)
   print(u.shape, round(d.kendallTau(ut[:, 0], ut[:, 1]), 3), round(d.spearmanRho(uc[:, 0], uc[:, 1]), 3))
   print(d.tailDependence(ug))

   print(d.fitT(returns)['df'], d.fitNormal(returns)['sigma'])
   print(d.fitLognormal(prices)['mu'], d.fitGamma(prices)['shape'])

sim
---

Simulators return arrays of shape ``(nSims, nSteps)``; ``heston`` returns
``prices`` and ``variances``. ``simulate(model, params, nSteps, nSims)``
dispatches by name.

.. code-block:: python

   sm = q.sim

   paths = sm.gbm(mu=0.03, sigma=0.25, nSteps=252, nSims=500, s0=190.0)
   spread = sm.ou(theta=3.0, mu=12.0, sigma=4.0, nSteps=252, nSims=500, x0=15.0)
   print(paths.shape, round(paths[:, -1].mean(), 2), round(spread[:, -1].mean(), 2))

   h = sm.heston(mu=0.03, kappa=2.0, theta=0.06, sigma=0.4, rho=-0.5, s0=190.0, nSteps=100, nSims=200)
   print(h['prices'].shape)

   print(sm.garch(1e-5, 0.08, 0.9, 252, 10).shape)
   print(sm.compoundPoisson(5.0, -0.02, 0.05, 252, 10, s0=190.0).shape)
   print(sm.markovSwitching(0.001, 0.01, -0.002, 0.03, 0.97, 0.9, 252, 10).shape)
   print(sm.arma([0.5], [0.2], 1.0, 252, 10).shape)

dimension
---------

``pca`` returns scores, loadings and explained variance; on a panel of curve
moves the first components are level, slope and curvature. ``kernelPca``,
``ica`` and ``tsne`` cover nonlinear structure, independent sources and 2D
embeddings.

.. code-block:: python

   dm = q.dimension

   curves = np.cumsum(rng.normal(size=(250, 6)), axis=0)
   p = dm.pca(curves, nComponents=3)
   print(np.round(p['explainedVarianceRatio'], 3))

   print(dm.kernelPca(X[:150], nComponents=2, gamma=0.5)['scores'].shape)
   print(dm.ica(X, nComponents=2)['sources'].shape)
   print(dm.tsne(X[:100], perplexity=15.0, nIter=250, seed=1)['embedding'].shape)

API
---

.. automodule:: sipQuant.quant.econometrics.regression

.. automodule:: sipQuant.quant.econometrics.stationarity

.. automodule:: sipQuant.quant.econometrics.diagnostics

.. automodule:: sipQuant.quant.econometrics.breaks

.. automodule:: sipQuant.quant.statespace

.. automodule:: sipQuant.quant.factor.capm

.. automodule:: sipQuant.quant.factor.pca

.. automodule:: sipQuant.quant.ml.clustering

.. automodule:: sipQuant.quant.ml.ensemble

.. automodule:: sipQuant.quant.ml.tree

.. automodule:: sipQuant.quant.fit.marginal

.. automodule:: sipQuant.quant.fit.copula

.. automodule:: sipQuant.quant.fit.dynamics

.. automodule:: sipQuant.quant.distributions.fitting

.. automodule:: sipQuant.quant.distributions.copulas

.. automodule:: sipQuant.quant.distributions.dependence

.. automodule:: sipQuant.quant.sim.diffusions

.. automodule:: sipQuant.quant.sim.discrete

.. automodule:: sipQuant.quant.sim.dispatch

.. automodule:: sipQuant.quant.dimension.linear

.. automodule:: sipQuant.quant.dimension.ica

.. automodule:: sipQuant.quant.dimension.tsne
