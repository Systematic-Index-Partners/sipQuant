"""
sipQuant.physical: Physical commodity pricing, logistics and reference data.

Modules
-------
commodity  : Seasonality, convenience yield, basis and grade adjustment.
units      : Mass unit conversion and price restatement.
containers : Container load sizing by cube and payload.
landed     : Landed cost with freight, insurance, duty and VAT.
incoterms  : Incoterms 2020 terms, named-place rules and cost split.
quality    : Settlement weight after moisture, foreign matter and shrink.
laytime    : Laytime, demurrage and despatch.
hs         : HS codes and shipping notes by commodity.
specs      : The SIP Global commodity spec catalog and tenor coverage.
"""

from . import commodity
from . import units
from . import containers
from . import landed
from . import incoterms
from . import quality
from . import laytime
from . import hs
from . import specs
