"""Machine learning models: regression tree, random forest, gradient boosting, k-means.

Functions
---------
regressionTree    : CART regression tree.
randomForest      : Random forest of regression trees.
gradientBoosting  : Gradient boosting with squared-error loss.
kMeans            : k-Means clustering with k-means++ initialisation.
"""

from .clustering import kMeans
from .ensemble import gradientBoosting, randomForest
from .tree import _buildTree, _featureImportances, _predictTree, regressionTree

__all__ = ['regressionTree', 'randomForest', 'gradientBoosting', 'kMeans']
