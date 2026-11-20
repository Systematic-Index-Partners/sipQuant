"""Principal component analysis and kernel PCA."""

import numpy as np

from ._core import _eigDesc, _sqDist


def pca(X, nComponents=None, center=True, scale=False):
    """Principal Component Analysis using SVD.

    Parameters
    ----------
    X : array-like
        Shape (n, p), input data.
    nComponents : int or None
        Number of components to return (default: all).
    center : bool
        Subtract column means (default True).
    scale : bool
        Divide by column standard deviations (default False).

    Returns
    -------
    dict with keys:
        components             : (nComponents, p) principal component directions.
        explainedVariance      : (nComponents,) variance explained by each component.
        explainedVarianceRatio : (nComponents,) fraction of total variance.
        scores                 : (n, nComponents) projected data.
        loadings               : (p, nComponents) loadings matrix.
        nComponents            : int.

    References
    ----------
    Jolliffe (2002), Principal Component Analysis, 2nd ed., Springer.
    """
    X = np.asarray(X, dtype=float)
    n, p = X.shape

    nComponents = min(n, p) if nComponents is None else int(nComponents)

    Xc = X.copy()
    if center:
        Xc -= np.mean(Xc, axis=0)
    if scale:
        stds = np.std(Xc, axis=0, ddof=1)
        stds[stds == 0] = 1.0
        Xc /= stds

    U, s, Vt = np.linalg.svd(Xc, full_matrices=False)

    explainedVariance = (s ** 2) / (n - 1)
    totalVariance = np.sum(explainedVariance)
    explainedVarianceRatio = explainedVariance / totalVariance if totalVariance > 0 else explainedVariance

    return {
        'components': Vt[:nComponents],
        'explainedVariance': explainedVariance[:nComponents],
        'explainedVarianceRatio': explainedVarianceRatio[:nComponents],
        'scores': U[:, :nComponents] * s[:nComponents],
        'loadings': Vt[:nComponents].T * s[:nComponents] / np.sqrt(n - 1),
        'nComponents': nComponents,
    }


def kernelPca(X, nComponents=2, kernel='rbf', gamma=1.0):
    """RBF kernel PCA.

    Builds K_ij = exp(-gamma * ||x_i - x_j||^2), centres it in feature space
    and eigendecomposes.

    Parameters
    ----------
    X : array-like
        Shape (n, p).
    nComponents : int
        Number of kernel PCA components (default 2).
    kernel : str
        Only 'rbf' is supported.
    gamma : float
        RBF bandwidth parameter.

    Returns
    -------
    dict with keys:
        scores      : (n, nComponents) projected data.
        eigenvalues : (nComponents,) leading eigenvalues of the centred kernel.

    References
    ----------
    Scholkopf, Smola, Muller (1998), Nonlinear Component Analysis as a Kernel
    Eigenvalue Problem, Neural Computation 10(5).
    """
    X = np.asarray(X, dtype=float)
    n = X.shape[0]

    K = np.exp(-float(gamma) * _sqDist(X))
    oneN = np.ones((n, n)) / n
    Kc = K - oneN @ K - K @ oneN + oneN @ K @ oneN

    eigVals, eigVecs = _eigDesc(Kc, int(nComponents))

    return {
        'scores': eigVecs * np.sqrt(np.maximum(eigVals, 1e-12))[None, :],
        'eigenvalues': eigVals,
    }
