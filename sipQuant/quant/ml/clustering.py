"""k-Means clustering."""

import numpy as np


def kMeans(X, k, maxIter=300, tol=1e-4, seed=None):
    """k-Means clustering with k-means++ initialisation.

    Parameters
    ----------
    X : array-like
        Shape (n, p).
    k : int
        Number of clusters.
    maxIter : int
        Maximum iterations.
    tol : float
        Centroid shift tolerance for convergence.
    seed : int or None
        RNG seed.

    Returns
    -------
    dict with keys:
        labels    : (n,) int array of cluster assignments.
        centroids : (k, p) centroid array.
        inertia   : float, sum of squared distances to assigned centroids.
        nIter     : int, iterations run.

    References
    ----------
    Arthur, Vassilvitskii (2007), k-means++: The Advantages of Careful Seeding.
    """
    X = np.asarray(X, dtype=float)
    n, p = X.shape
    k = int(k)

    rng = np.random.default_rng(seed)

    centroids = np.empty((k, p))
    centroids[0] = X[rng.integers(0, n)]
    for c in range(1, k):
        distSq = np.min(np.sum((X[:, None, :] - centroids[None, :c, :]) ** 2, axis=2), axis=1)
        centroids[c] = X[rng.choice(n, p=distSq / np.sum(distSq))]

    labels = np.zeros(n, dtype=int)

    for iteration in range(maxIter):
        labels = np.argmin(np.sum((X[:, None, :] - centroids[None, :, :]) ** 2, axis=2), axis=1)

        newCentroids = centroids.copy()
        for c in range(k):
            mask = labels == c
            if mask.any():
                newCentroids[c] = X[mask].mean(axis=0)

        shift = float(np.max(np.linalg.norm(newCentroids - centroids, axis=1)))
        centroids = newCentroids

        if shift < tol:
            break

    return {
        'labels': labels,
        'centroids': centroids,
        'inertia': float(np.sum((X - centroids[labels]) ** 2)),
        'nIter': iteration + 1,
    }
