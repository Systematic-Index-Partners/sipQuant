statespace — State-Space Estimation
===================================

.. module:: sipQuant.statespace

Local-level Kalman filtering with a hub regressor, missing observations and
per-anchor-type measurement noise, plus random-effects pooling across markets.

Key Functions
-------------

``kalmanLocalLevel(y, sigmaEta2, sigmaEps2, x=None, beta=0.0, s0=None, P0=None)``
    Kalman filter for ``s_t = s_{t-1} + eta_t``, ``y_t = s_t + beta * x_t + eps_t``.
    NaN in ``y`` means predict only. Returns ``{filteredState, filteredVariance,
    predictedState, predictedVariance, innovations, innovationVariances, logLikelihood}``.

``fitLocalLevel(y, x=None, groups=None)``
    Maximum likelihood estimate of the variances (one measurement variance per group
    label) and ``beta``, with delta-method standard errors. Returns ``{sigmaEta2,
    sigmaEps2, beta, seSigmaEta2, seSigmaEps2, seBeta, groupLabels, logLikelihood, filter}``.

``partialPool(estimates, standardErrors)``
    DerSimonian-Laird random-effects pooling. Returns ``{tau2, pooledMean, pooledSE,
    shrinkageWeights, shrunkEstimates, shrunkSE}``.

.. code-block:: python

   import sipQuant as sq

   fit = sq.statespace.fitLocalLevel(y, x=hub, groups=anchorType)
   pooled = sq.statespace.partialPool([0.8, 1.1, 0.9], [0.10, 0.20, 0.15])
