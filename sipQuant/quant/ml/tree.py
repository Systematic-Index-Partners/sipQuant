"""CART regression tree."""

import numpy as np


def _buildTree(X, y, maxDepth, minSamplesSplit, depth=0):
    """Recursively build a CART regression tree as nested dicts."""
    n, p = X.shape

    if depth >= maxDepth or n < minSamplesSplit or n == 1:
        return {'leaf': True, 'value': float(np.mean(y))}

    bestMse = np.inf
    bestFeature = None
    bestThreshold = None
    nodeMse = float(np.var(y) * n)

    for feature in range(p):
        xCol = X[:, feature]
        thresholds = np.unique(xCol)
        if len(thresholds) < 2:
            continue

        for thresh in (thresholds[:-1] + thresholds[1:]) / 2.0:
            leftMask = xCol <= thresh
            nLeft = int(np.sum(leftMask))
            nRight = n - nLeft

            if nLeft == 0 or nRight == 0:
                continue

            mse = nLeft * float(np.var(y[leftMask])) + nRight * float(np.var(y[~leftMask]))

            if mse < bestMse:
                bestMse = mse
                bestFeature = feature
                bestThreshold = thresh

    if bestFeature is None:
        return {'leaf': True, 'value': float(np.mean(y))}

    leftMask = X[:, bestFeature] <= bestThreshold
    rightMask = ~leftMask

    return {
        'leaf': False,
        'feature': bestFeature,
        'threshold': bestThreshold,
        'left': _buildTree(X[leftMask], y[leftMask], maxDepth, minSamplesSplit, depth + 1),
        'right': _buildTree(X[rightMask], y[rightMask], maxDepth, minSamplesSplit, depth + 1),
        'nSamples': n,
        'impurityDecrease': float((nodeMse - bestMse) / n),
    }


def _predictTree(tree, x):
    """Predict one sample by walking a tree dict."""
    while not tree['leaf']:
        tree = tree['left'] if x[tree['feature']] <= tree['threshold'] else tree['right']
    return tree['value']


def _featureImportances(tree, nFeatures):
    """Normalised impurity-decrease importances accumulated over a tree."""
    importances = np.zeros(nFeatures)
    stack = [tree]
    while stack:
        node = stack.pop()
        if node['leaf']:
            continue
        importances[node['feature']] += node.get('impurityDecrease', 0.0) * node.get('nSamples', 1)
        stack.extend((node['left'], node['right']))
    total = np.sum(importances)
    return importances / total if total > 0 else importances


def regressionTree(X, y, maxDepth=5, minSamplesSplit=5):
    """CART regression tree.

    Greedy binary splitting on mid-points between unique feature values,
    minimising the summed within-node squared error.

    Parameters
    ----------
    X : array-like
        Shape (n, p).
    y : array-like
        Shape (n,).
    maxDepth : int
        Maximum depth of the tree.
    minSamplesSplit : int
        Minimum samples to consider a split.

    Returns
    -------
    dict with keys:
        tree    : nested dict representing the fitted tree.
        predict : callable(X_new) -> (n,) predictions.

    References
    ----------
    Breiman, Friedman, Olshen, Stone (1984), Classification and Regression Trees.
    """
    X = np.asarray(X, dtype=float)
    y = np.asarray(y, dtype=float)

    tree = _buildTree(X, y, maxDepth, minSamplesSplit)

    def predict(Xnew):
        Xnew = np.atleast_2d(np.asarray(Xnew, dtype=float))
        return np.array([_predictTree(tree, xi) for xi in Xnew])

    return {
        'tree': tree,
        'predict': predict,
    }
