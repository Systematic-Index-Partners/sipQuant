"""Tree ensembles: random forest and gradient boosting."""

import numpy as np

from .tree import _buildTree, _featureImportances, _predictTree, regressionTree


def randomForest(X, y, nTrees=50, maxDepth=4, minSamplesSplit=5, maxFeatures=None, seed=None):
    """Random forest of regression trees with bootstrap sampling.

    Parameters
    ----------
    X : array-like
        Shape (n, p).
    y : array-like
        Shape (n,).
    nTrees : int
        Number of trees in the forest.
    maxDepth : int
        Maximum depth per tree.
    minSamplesSplit : int
        Minimum samples per split.
    maxFeatures : int or None
        Features per tree subspace (default: p // 3 or 1).
    seed : int or None
        RNG seed.

    Returns
    -------
    dict with keys:
        trees              : list of dicts with 'tree' and 'featIdx'.
        featureImportances : (p,) mean normalised importance across trees.
        predict            : callable(X_new) -> (n,) predictions.

    References
    ----------
    Breiman (2001), Random Forests, Machine Learning 45(1).
    """
    X = np.asarray(X, dtype=float)
    y = np.asarray(y, dtype=float)
    n, p = X.shape

    if maxFeatures is None:
        maxFeatures = max(1, p // 3)
    maxFeatures = int(maxFeatures)

    rng = np.random.default_rng(seed)
    trees = []
    importancesAll = np.zeros((nTrees, p))

    for t in range(nTrees):
        idx = rng.integers(0, n, size=n)
        featIdx = rng.choice(p, size=min(maxFeatures, p), replace=False)
        treeDict = _buildTree(X[idx][:, featIdx], y[idx], maxDepth, minSamplesSplit)
        trees.append({'tree': treeDict, 'featIdx': featIdx})
        importancesAll[t, featIdx] += _featureImportances(treeDict, len(featIdx))

    featureImportances = np.mean(importancesAll, axis=0)
    total = np.sum(featureImportances)
    if total > 0:
        featureImportances /= total

    def predict(Xnew):
        Xnew = np.atleast_2d(np.asarray(Xnew, dtype=float))
        return np.mean([[_predictTree(td['tree'], xi) for xi in Xnew[:, td['featIdx']]] for td in trees], axis=0)

    return {
        'trees': trees,
        'featureImportances': featureImportances,
        'predict': predict,
    }


def gradientBoosting(X, y, nEstimators=50, learningRate=0.1, maxDepth=3, minSamplesSplit=5):
    """Gradient boosting with squared-error loss.

    Fits sequentially, F_m(x) = F_{m-1}(x) + lr * h_m(x), where h_m is a
    regression tree fitted to the current residuals.

    Parameters
    ----------
    X : array-like
        Shape (n, p).
    y : array-like
        Shape (n,).
    nEstimators : int
        Number of boosting rounds.
    learningRate : float
        Shrinkage factor.
    maxDepth : int
        Maximum tree depth.
    minSamplesSplit : int
        Minimum samples per split.

    Returns
    -------
    dict with keys:
        estimators        : list of tree dicts.
        predict           : callable(X_new) -> (n,) predictions.
        trainingResiduals : (n,) residuals after all estimators.

    References
    ----------
    Friedman (2001), Greedy Function Approximation: A Gradient Boosting Machine,
    Annals of Statistics 29(5).
    """
    X = np.asarray(X, dtype=float)
    y = np.asarray(y, dtype=float)

    initValue = float(np.mean(y))
    F = np.full(len(y), initValue)
    estimators = []

    for _ in range(nEstimators):
        treeResult = regressionTree(X, y - F, maxDepth=maxDepth, minSamplesSplit=minSamplesSplit)
        F = F + learningRate * treeResult['predict'](X)
        estimators.append(treeResult['tree'])

    def predict(Xnew):
        Xnew = np.atleast_2d(np.asarray(Xnew, dtype=float))
        Fpred = np.full(len(Xnew), initValue)
        for tree in estimators:
            Fpred += learningRate * np.array([_predictTree(tree, xi) for xi in Xnew])
        return Fpred

    return {
        'estimators': estimators,
        'predict': predict,
        'trainingResiduals': y - F,
    }
