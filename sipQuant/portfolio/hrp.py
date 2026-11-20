"""Hierarchical Risk Parity."""

from itertools import combinations

import numpy as np


def _singleLinkage(dist):
    """Single-linkage merge list of (leftId, rightId); merged cluster k gets id n + k."""
    n = dist.shape[0]
    d = {(i, j): dist[i, j] for i in range(n) for j in range(i + 1, n)}
    active = list(range(n))
    linkage = []
    for nextId in range(n, 2 * n - 1):
        ci, cj = min(combinations(active, 2), key=d.__getitem__)
        linkage.append((ci, cj))
        active.remove(ci)
        active.remove(cj)
        for ck in active:
            d[(ck, nextId)] = min(d[tuple(sorted((ci, ck)))], d[tuple(sorted((cj, ck)))])
        active.append(nextId)
    return linkage


def _quasiDiag(linkage, n):
    """Leaf order from an in-order traversal of the merge tree."""
    children = {n + k: pair for k, pair in enumerate(linkage)}

    def inOrder(node):
        return [node] if node < n else inOrder(children[node][0]) + inOrder(children[node][1])

    return inOrder(n + len(linkage) - 1)


def _clusterVar(cov, idx):
    """Variance of a cluster under inverse-variance weights."""
    sub = cov[np.ix_(idx, idx)]
    inv = np.linalg.inv(sub + np.eye(len(idx)) * 1e-10)
    wIvp = inv @ np.ones(len(idx)) / (np.ones(len(idx)) @ inv @ np.ones(len(idx)))
    return float(wIvp @ sub @ wIvp)


def _recursiveBisection(cov):
    """Top-down inverse-variance allocation over an ordered covariance matrix."""
    weights = np.ones(len(cov))

    def bisect(items):
        if len(items) <= 1:
            return
        left, right = items[:len(items) // 2], items[len(items) // 2:]
        vL, vR = _clusterVar(cov, left), _clusterVar(cov, right)
        alphaL = 1.0 - vL / (vL + vR) if vL + vR > 0 else 0.5
        weights[left] *= alphaL
        weights[right] *= 1.0 - alphaL
        bisect(left)
        bisect(right)

    bisect(list(range(len(cov))))
    return weights


def hrp(returns):
    """Hierarchical Risk Parity.

    Clusters assets on the correlation distance sqrt((1 - rho) / 2) with
    single linkage, reorders the covariance matrix so similar assets are
    adjacent, then allocates by recursive bisection on inverse-variance
    cluster risk.

    Parameters
    ----------
    returns : array-like
        (T, n) return matrix.

    Returns
    -------
    dict
        weights : (n,) non-negative weights summing to one.
        order : list of asset indices in quasi-diagonal order.

    References
    ----------
    Lopez de Prado, M. (2016). Building diversified portfolios that
    outperform out of sample. Journal of Portfolio Management, 42(4).
    """
    returns = np.asarray(returns, dtype=float)
    n = returns.shape[1]
    cov = np.cov(returns.T)
    stdDev = np.maximum(np.sqrt(np.diag(cov)), 1e-12)
    corr = cov / np.outer(stdDev, stdDev)
    np.fill_diagonal(corr, 1.0)

    dist = np.sqrt(np.clip((1.0 - corr) / 2.0, 0.0, 1.0))
    order = _quasiDiag(_singleLinkage(dist), n)
    w = np.zeros(n)
    w[order] = _recursiveBisection(cov[np.ix_(order, order)])
    w = np.maximum(w, 0.0)
    if w.sum() > 1e-12:
        w /= w.sum()
    return {'weights': w, 'order': order}
