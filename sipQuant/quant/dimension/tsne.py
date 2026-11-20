"""t-distributed stochastic neighbour embedding."""

import numpy as np

from ._core import _sqDist


def _affinities(distSq, perplexity):
    """Symmetrised Gaussian affinities with per-point bandwidth matched to perplexity."""
    n = len(distSq)
    logPerp = np.log(perplexity)
    P = np.zeros((n, n))

    for i in range(n):
        betaMin = -np.inf
        betaMax = np.inf
        beta = 1.0
        diSq = distSq[i]

        for _ in range(50):
            expD = np.exp(-beta * diSq)
            expD[i] = 0.0
            sumExpD = np.sum(expD) or 1e-12
            Hdiff = np.log(sumExpD) + beta * np.sum(diSq * expD) / sumExpD - logPerp
            if abs(Hdiff) < 1e-5:
                break
            if Hdiff > 0:
                betaMin = beta
                beta = beta * 2.0 if betaMax == np.inf else (beta + betaMax) / 2.0
            else:
                betaMax = beta
                beta = beta / 2.0 if betaMin == -np.inf else (beta + betaMin) / 2.0

        P[i] = expD / sumExpD

    return np.maximum((P + P.T) / (2.0 * n), 1e-12)


def tsne(X, nComponents=2, perplexity=30.0, nIter=500, lr=200.0, seed=None):
    """t-SNE dimensionality reduction.

    Computes pairwise affinities in the input space with a Gaussian kernel
    calibrated to the perplexity, then minimises the KL divergence to
    Student-t affinities in the embedding by momentum gradient descent with
    adaptive gains and early exaggeration.

    Parameters
    ----------
    X : array-like
        Shape (n, p).
    nComponents : int
        Embedding dimension (default 2).
    perplexity : float
        Effective number of neighbours (default 30).
    nIter : int
        Gradient descent iterations (default 500).
    lr : float
        Learning rate (default 200).
    seed : int or None
        RNG seed.

    Returns
    -------
    dict with key:
        embedding : (n, nComponents) low-dimensional coordinates.

    References
    ----------
    van der Maaten, Hinton (2008), Visualizing Data using t-SNE, Journal of
    Machine Learning Research 9.
    """
    X = np.asarray(X, dtype=float)
    n = X.shape[0]
    nComponents = int(nComponents)

    rng = np.random.default_rng(seed)

    P = 4.0 * _affinities(_sqDist(X), float(perplexity))

    Y = rng.standard_normal((n, nComponents)) * 0.01
    velocity = np.zeros_like(Y)
    gains = np.ones_like(Y)
    momentum = 0.5

    for iteration in range(nIter):
        if iteration == 100:
            P /= 4.0
        if iteration == 250:
            momentum = 0.8

        num = 1.0 / (1.0 + _sqDist(Y))
        np.fill_diagonal(num, 0.0)
        Q = np.maximum(num / np.maximum(np.sum(num), 1e-12), 1e-12)

        W = (P - Q) * num
        grad = 4.0 * (np.sum(W, axis=1)[:, None] * Y - W @ Y)

        gainUpdate = np.where((grad > 0) != (velocity > 0), 0.2, 0.8)
        gains = np.maximum(gains * gainUpdate + (1 - gainUpdate) * 0.01, 0.01)

        velocity = momentum * velocity - lr * gains * grad
        Y += velocity
        Y -= np.mean(Y, axis=0)

    return {'embedding': Y}
