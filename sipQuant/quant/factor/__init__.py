"""Factor models for asset returns.

Functions
---------
capm         : CAPM regression: alpha, beta, R-squared, t-stats, p-values.
rollingBeta  : Rolling CAPM beta over a moving window.
pcaFactors   : PCA-based factor extraction from a returns panel.
"""

from .capm import capm, rollingBeta
from .pca import pcaFactors

__all__ = ['capm', 'rollingBeta', 'pcaFactors']
