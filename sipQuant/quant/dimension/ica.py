"""Independent component analysis."""

import numpy as np

from ._core import _eigDesc


def ica(X, nComponents=None, maxIter=200, tol=1e-4):
    """FastICA with deflation.

    Whitens X, then for each component iterates
    w <- E[X g(w'X)] - E[g'(w'X)] w, orthogonalises against earlier
    components and normalises, with g(u) = tanh(u).

    Parameters
    ----------
    X : array-like
        Shape (n, p).
    nComponents : int or None
        Number of independent components (default: min(n, p)).
    maxIter : int
        Maximum iterations per component.
    tol : float
        Convergence tolerance.

    Returns
    -------
    dict with keys:
        components  : (nComponents, p) unmixing directions in the original space.
        sources     : (n, nComponents) estimated independent sources.
        nComponents : int.

    References
    ----------
    Hyvarinen, Oja (2000), Independent Component Analysis: Algorithms and
    Applications, Neural Networks 13(4-5).
    """
    X = np.asarray(X, dtype=float)
    n, p = X.shape

    nComponents = min(n, p) if nComponents is None else int(nComponents)

    Xc = X - np.mean(X, axis=0)
    eigVals, eigVecs = _eigDesc(Xc.T @ Xc / (n - 1), nComponents)

    whitener = eigVecs / np.sqrt(np.maximum(eigVals, 1e-12))[None, :]
    Xwhite = Xc @ whitener

    rng = np.random.default_rng(42)
    W = np.zeros((nComponents, nComponents))

    for c in range(nComponents):
        w = rng.standard_normal(nComponents)
        w /= np.linalg.norm(w)

        for _ in range(maxIter):
            g = np.tanh(Xwhite @ w)
            wNew = (Xwhite.T @ g) / n - np.mean(1.0 - g ** 2) * w

            for j in range(c):
                wNew -= (wNew @ W[j]) * W[j]

            norm = np.linalg.norm(wNew)
            if norm < 1e-15:
                break
            wNew /= norm

            delta = np.abs(np.abs(wNew @ w) - 1.0)
            w = wNew
            if delta < tol:
                break

        W[c] = w

    return {
        'components': W @ whitener.T,
        'sources': Xwhite @ W.T,
        'nComponents': nComponents,
    }
