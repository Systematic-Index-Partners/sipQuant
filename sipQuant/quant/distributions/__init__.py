"""Copula sampling, dependence measures and distribution fitting.

Copulas
-------
gaussianCopula, tCopula, claytonCopula, gumbelCopula

Dependence
----------
tailDependence, kendallTau, spearmanRho

Fitting
-------
fitNormal, fitLognormal, fitT, fitGamma
"""

from .copulas import gaussianCopula, tCopula, claytonCopula, gumbelCopula
from .dependence import tailDependence, kendallTau, spearmanRho
from .fitting import fitNormal, fitLognormal, fitT, fitGamma

__all__ = [
    'gaussianCopula', 'tCopula', 'claytonCopula', 'gumbelCopula',
    'tailDependence', 'kendallTau', 'spearmanRho',
    'fitNormal', 'fitLognormal', 'fitT', 'fitGamma',
]
