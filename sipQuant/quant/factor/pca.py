"""PCA-based statistical factors."""

import numpy as np


def pcaFactors(returns, nFactors=3):
    """Extract PCA-based factors from a returns panel.

    Demeans the returns, takes the SVD, and computes factor returns,
    loadings and per-asset R-squared of the factor model fit.

    Parameters
    ----------
    returns : array-like
        Shape (T, n), T time periods, n assets.
    nFactors : int
        Number of PCA factors to extract.

    Returns
    -------
    dict with keys:
        factors           : (T, nFactors) factor time series.
        loadings          : (n, nFactors) factor loadings.
        explainedVariance : (nFactors,) variance explained per factor.
        factorReturns     : (T, nFactors) alias for factors.
        residuals         : (T, n) idiosyncratic residuals.
        rSquaredByAsset   : (n,) per-asset R-squared of the factor fit.

    References
    ----------
    Connor, Korajczyk (1986), Performance Measurement with the Arbitrage
    Pricing Theory, Journal of Financial Economics 15(3).
    """
    returns = np.asarray(returns, dtype=float)
    T = returns.shape[0]
    nFactors = int(nFactors)

    Rc = returns - np.mean(returns, axis=0)
    U, s, Vt = np.linalg.svd(Rc, full_matrices=False)

    factors = U[:, :nFactors] * s[:nFactors]
    loadings = Vt[:nFactors].T
    residuals = Rc - factors @ loadings.T

    ssTot = np.sum(Rc ** 2, axis=0)
    ssRes = np.sum(residuals ** 2, axis=0)

    return {
        'factors': factors,
        'loadings': loadings,
        'explainedVariance': ((s ** 2) / (T - 1))[:nFactors],
        'factorReturns': factors,
        'residuals': residuals,
        'rSquaredByAsset': np.where(ssTot > 0, 1.0 - ssRes / np.where(ssTot > 0, ssTot, 1.0), 0.0),
    }
