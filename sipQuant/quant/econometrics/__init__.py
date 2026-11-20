"""
Regression, residual diagnostics, stationarity and structural break tests.

Modules
-------
regression   : ols, huberRegression, theilSen, madVol.
diagnostics  : whiteTest, breuschPaganTest, durbinWatson, ljungBox.
stationarity : adfTest, kpssTest, grangerCausality.
breaks       : chowTest, baiPerron, cusum, dieboldMariano.
"""

from .regression import ols, huberRegression, theilSen, madVol
from .diagnostics import whiteTest, breuschPaganTest, durbinWatson, ljungBox
from .stationarity import adfTest, kpssTest, grangerCausality
from .breaks import chowTest, baiPerron, cusum, dieboldMariano
from ._core import (_tCdfScalar, _tCdf, _betaInc, _betaCf, _logBeta,
                    _chiSqCdf, _gammaInc, _chiSqInv)
