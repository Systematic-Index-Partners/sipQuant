"""Dimensionality reduction methods.

Functions
---------
pca       : Principal Component Analysis via SVD.
kernelPca : RBF kernel PCA.
ica       : FastICA (deflation).
tsne      : t-SNE embedding.
"""

from .ica import ica
from .linear import kernelPca, pca
from .tsne import tsne

__all__ = ['pca', 'kernelPca', 'ica', 'tsne']
