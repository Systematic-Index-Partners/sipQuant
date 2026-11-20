portfolio: Portfolio construction
=================================

``sq.portfolio`` builds long only (or, where supported, long short) weights
from expected returns and a covariance matrix, or directly from a return
history. Weights sum to one.

.. code-block:: python

   import numpy as np
   import sipQuant as sq

   rng = np.random.default_rng(5)
   R = rng.multivariate_normal([0.0004, 0.0003, 0.0005, 0.0002],
                               np.diag([1.2, 0.8, 1.6, 0.5]) * 1e-4, 750)
   mu = R.mean(axis=0) * 252
   cov = np.cov(R.T) * 252

Mean variance and max Sharpe
----------------------------

``meanVariance(mu, cov, targetReturn=None, allowShort=False)`` gives the
minimum variance portfolio, or the minimum variance portfolio for a target
return. ``maxSharpe(mu, cov, rf=0.0)`` maximises the Sharpe ratio. Both return
``weights``, ``return``, ``volatility`` and ``sharpe``.

.. code-block:: python

   mv = sq.portfolio.meanVariance(mu, cov)
   ms = sq.portfolio.maxSharpe(mu, cov, rf=0.03)
   print(np.round(mv['weights'], 3), round(mv['volatility'], 4))
   print(np.round(ms['weights'], 3), round(ms['sharpe'], 3))

Efficient frontier
------------------

``efficientFrontier(mu, cov, nPoints=50)`` returns ``returns``,
``volatilities`` and one row of ``weights`` per point.

.. code-block:: python

   ef = sq.portfolio.efficientFrontier(mu, cov, nPoints=20)
   print(ef['weights'].shape)

Hierarchical risk parity and risk parity
----------------------------------------

``hrp(returns)`` clusters assets by correlation and allocates by recursive
bisection; it returns ``weights`` and the cluster ``order``.
``riskParity(cov)`` equalises risk contributions and returns ``weights`` and
``riskContributions``.

.. code-block:: python

   print(np.round(sq.portfolio.hrp(R)['weights'], 3))
   rp = sq.portfolio.riskParity(cov)
   print(np.round(rp['riskContributions'], 4))

Black Litterman
---------------

``blackLitterman(mu, cov, P, Q, Omega=None, tau=0.05)`` blends the prior
``mu`` with views ``P @ mu = Q``. It returns the posterior ``muBL``, ``covBL``
and the resulting ``weights``.

.. code-block:: python

   P = np.array([[1.0, -1.0, 0.0, 0.0]])
   Q = np.array([0.03])
   bl = sq.portfolio.blackLitterman(mu, cov, P, Q)
   print(np.round(bl['muBL'], 4), np.round(bl['weights'], 3))

Minimum CVaR
------------

``minCvar(returns, alpha=0.05)`` minimises historical expected shortfall and
returns ``weights``, ``var`` and ``cvar``.

.. code-block:: python

   mc = sq.portfolio.minCvar(R, alpha=0.05)
   print(np.round(mc['weights'], 3), round(mc['cvar'], 5))

API
---

.. automodule:: sipQuant.portfolio.meanvariance

.. automodule:: sipQuant.portfolio.hrp

.. automodule:: sipQuant.portfolio.allocation
