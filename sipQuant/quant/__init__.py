"""
sipQuant.quant: Statistics, econometrics, simulation and machine learning.

Modules
-------
econometrics  : OLS, robust regression, stationarity and structural break tests.
statespace    : Kalman local level, MLE and partial pooling.
factor        : CAPM, rolling beta and PCA factors.
ml            : Regression trees, random forest, gradient boosting and k-means.
fit           : Calibration of OU, Levy-OU, GARCH, Heston, copulas and distributions.
distributions : Normal, lognormal, t, gamma and copula distributions.
sim           : GBM, OU, Levy-OU, GARCH, Heston and ARMA simulation.
dimension     : PCA, kernel PCA, t-SNE and ICA.
"""

from . import econometrics
from . import statespace
from . import factor
from . import ml
from . import fit
from . import distributions
from . import sim
from . import dimension
