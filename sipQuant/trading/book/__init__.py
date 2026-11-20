"""OTC dealer book: net Greeks, hedge ratios, P&L attribution, scenarios and margin."""

from .greeks import netGreeks, hedgeRatios, _directionSign
from .analysis import pnlAttribution, scenarioShock, bookSummary, marginEstimate
