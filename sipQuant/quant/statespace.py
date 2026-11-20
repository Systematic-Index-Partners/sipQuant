"""
State-space estimation: local-level Kalman filter, maximum likelihood and partial pooling.

Functions
---------
kalmanLocalLevel : Kalman filter for a local-level model with regressor and missing data.
fitLocalLevel    : Maximum likelihood estimation of the local-level model.
partialPool      : Random-effects pooling of per-market coefficients.
"""

import numpy as np


def _nelderMead(f, x0, step=0.5, maxIter=2000, tol=1e-9):
    """Nelder-Mead simplex minimiser."""
    n = len(x0)
    simplex = np.vstack([x0] + [x0 + step * np.eye(n)[i] for i in range(n)])
    values = np.array([f(p) for p in simplex])
    for _ in range(maxIter):
        order = np.argsort(values)
        simplex, values = simplex[order], values[order]
        if abs(values[-1] - values[0]) < tol and np.max(np.abs(simplex[1:] - simplex[0])) < 1e-7:
            break
        centroid = simplex[:-1].mean(axis=0)
        reflected = centroid + (centroid - simplex[-1])
        fReflected = f(reflected)
        if fReflected < values[0]:
            expanded = centroid + 2 * (centroid - simplex[-1])
            fExpanded = f(expanded)
            if fExpanded < fReflected:
                simplex[-1], values[-1] = expanded, fExpanded
            else:
                simplex[-1], values[-1] = reflected, fReflected
        elif fReflected < values[-2]:
            simplex[-1], values[-1] = reflected, fReflected
        else:
            contracted = centroid + 0.5 * ((reflected if fReflected < values[-1] else simplex[-1]) - centroid)
            fContracted = f(contracted)
            if fContracted < min(fReflected, values[-1]):
                simplex[-1], values[-1] = contracted, fContracted
            else:
                simplex[1:] = simplex[0] + 0.5 * (simplex[1:] - simplex[0])
                values[1:] = [f(p) for p in simplex[1:]]
    best = np.argmin(values)
    return simplex[best], values[best]


def _numericalHessian(f, x, h=1e-3):
    """Central finite-difference Hessian."""
    n = len(x)
    H = np.zeros((n, n))
    f0 = f(x)
    for i in range(n):
        ei = np.eye(n)[i] * h
        H[i, i] = (f(x + ei) - 2 * f0 + f(x - ei)) / h ** 2
        for j in range(i + 1, n):
            ej = np.eye(n)[j] * h
            H[i, j] = H[j, i] = (f(x + ei + ej) - f(x + ei - ej) - f(x - ei + ej) + f(x - ei - ej)) / (4 * h ** 2)
    return H


def kalmanLocalLevel(y, sigmaEta2, sigmaEps2, x=None, beta=0.0, s0=None, P0=None):
    """
    Kalman filter for a local-level model with a regressor and missing data.

    State s_t = s_{t-1} + eta_t, eta ~ N(0, sigmaEta2).
    Measurement y_t = s_t + beta * x_t + eps_t, eps ~ N(0, sigmaEps2_t).
    Where y_t is NaN the state is predicted only and its variance keeps growing.

    Parameters
    ----------
    y : array_like
        Observations on a regular grid, NaN where missing.
    sigmaEta2 : float
        State innovation variance.
    sigmaEps2 : float or array_like
        Measurement noise variance, scalar or one value per period.
    x : array_like, optional
        Regressor series, same length as y, no NaN.
    beta : float, optional
        Regressor coefficient. Default 0.
    s0 : float, optional
        Prior state mean. Default first observed (y - beta * x).
    P0 : float, optional
        Prior state variance. Default 1e7 (diffuse); the first observation
        is then excluded from the log-likelihood.

    Returns
    -------
    dict
        filteredState, filteredVariance, predictedState, predictedVariance,
        innovations, innovationVariances, logLikelihood.
    """
    y = np.asarray(y, dtype=float)
    n = len(y)
    xb = beta * np.asarray(x, dtype=float) if x is not None else np.zeros(n)
    eps2 = np.broadcast_to(np.asarray(sigmaEps2, dtype=float), (n,))
    diffuse = P0 is None
    s = s0 if s0 is not None else (y - xb)[~np.isnan(y)][0]
    P = 1e7 if diffuse else P0

    filteredState, filteredVariance = np.full(n, np.nan), np.full(n, np.nan)
    predictedState, predictedVariance = np.full(n, np.nan), np.full(n, np.nan)
    innovations, innovationVariances = np.full(n, np.nan), np.full(n, np.nan)
    logLikelihood = 0.0
    skipFirst = diffuse

    for t in range(n):
        if t > 0:
            P = P + sigmaEta2
        predictedState[t], predictedVariance[t] = s, P
        if np.isnan(y[t]):
            filteredState[t], filteredVariance[t] = s, P
            continue
        v = y[t] - s - xb[t]
        F = P + eps2[t]
        innovations[t], innovationVariances[t] = v, F
        if skipFirst:
            skipFirst = False
        else:
            logLikelihood -= 0.5 * (np.log(2 * np.pi * F) + v * v / F)
        K = P / F
        s = s + K * v
        P = P * (1 - K)
        filteredState[t], filteredVariance[t] = s, P

    return {
        'filteredState': filteredState,
        'filteredVariance': filteredVariance,
        'predictedState': predictedState,
        'predictedVariance': predictedVariance,
        'innovations': innovations,
        'innovationVariances': innovationVariances,
        'logLikelihood': logLikelihood,
    }


def fitLocalLevel(y, x=None, groups=None):
    """
    Maximum likelihood estimation of the local-level model.

    Optimises log-variances (and beta when x is given) with Nelder-Mead.
    Standard errors come from a numerical Hessian of the negative
    log-likelihood, mapped to variance space by the delta method.

    Parameters
    ----------
    y : array_like
        Observations on a regular grid, NaN where missing.
    x : array_like, optional
        Regressor series, same length as y, no NaN.
    groups : array_like, optional
        Anchor type per period, aligned with y. One measurement variance
        is estimated per distinct label.

    Returns
    -------
    dict
        sigmaEta2, sigmaEps2 (array ordered as groupLabels), beta (None
        without x), seSigmaEta2, seSigmaEps2, seBeta, groupLabels,
        logLikelihood, filter (kalmanLocalLevel output at the estimates)
    """
    y = np.asarray(y, dtype=float)
    labels, index = np.unique(np.zeros(len(y)) if groups is None else np.asarray(groups), return_inverse=True)
    k = len(labels)
    xa = None if x is None else np.asarray(x, dtype=float)

    def unpack(theta):
        return np.exp(theta[0]), np.exp(theta[1:1 + k]), (theta[1 + k] if xa is not None else 0.0)

    def negLogLik(theta):
        eta2, eps2, beta = unpack(theta)
        return -kalmanLocalLevel(y, eta2, eps2[index], xa, beta)['logLikelihood']

    scale = np.log(np.nanvar(np.diff(y[~np.isnan(y)])) / 2 + 1e-12)
    theta0 = np.concatenate([np.full(1 + k, scale), [0.0] if xa is not None else []])
    theta, value = _nelderMead(negLogLik, theta0)
    theta, value = _nelderMead(negLogLik, theta)

    eta2, eps2, beta = unpack(theta)
    cov = np.linalg.pinv(_numericalHessian(negLogLik, theta))
    se = np.sqrt(np.abs(np.diag(cov)))

    return {
        'sigmaEta2': eta2,
        'sigmaEps2': eps2,
        'beta': beta if xa is not None else None,
        'seSigmaEta2': eta2 * se[0],
        'seSigmaEps2': eps2 * se[1:1 + k],
        'seBeta': se[1 + k] if xa is not None else None,
        'groupLabels': labels,
        'logLikelihood': -value,
        'filter': kalmanLocalLevel(y, eta2, eps2[index], xa, beta),
    }


def partialPool(estimates, standardErrors):
    """
    Random-effects pooling of per-market coefficients.

    DerSimonian-Laird estimate of between-market variance tau2 (floored at
    0), inverse-variance pooled mean, and empirical-Bayes shrinkage of each
    market toward it.

    Parameters
    ----------
    estimates : array_like
        Per-market coefficient estimates.
    standardErrors : array_like
        Their standard errors.

    Returns
    -------
    dict
        tau2, pooledMean, pooledSE, shrinkageWeights (w_i = tau2 / (tau2 + se_i^2)),
        shrunkEstimates (w_i * b_i + (1 - w_i) * pooledMean), shrunkSE
        (sqrt(w_i * se_i^2 + (1 - w_i)^2 * pooledSE^2))
    """
    b = np.asarray(estimates, dtype=float)
    v = np.asarray(standardErrors, dtype=float) ** 2
    wFixed = 1.0 / v
    fixedMean = wFixed @ b / wFixed.sum()
    Q = wFixed @ (b - fixedMean) ** 2
    tau2 = max(0.0, (Q - (len(b) - 1)) / (wFixed.sum() - (wFixed ** 2).sum() / wFixed.sum()))
    wRandom = 1.0 / (v + tau2)
    pooledMean = wRandom @ b / wRandom.sum()
    pooledSE = np.sqrt(1.0 / wRandom.sum())
    shrink = tau2 / (tau2 + v)

    return {
        'tau2': tau2,
        'pooledMean': pooledMean,
        'pooledSE': pooledSE,
        'shrinkageWeights': shrink,
        'shrunkEstimates': shrink * b + (1 - shrink) * pooledMean,
        'shrunkSE': np.sqrt(shrink * v + (1 - shrink) ** 2 * pooledSE ** 2),
    }
