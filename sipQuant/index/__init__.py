"""IOSCO-aligned commodity index infrastructure: calculation, audit trail, restatement, roll schedule, proxy regression and backtesting.

Modules
-------
calculation : calculateIndex, rollSchedule, backtestIndex.
audit       : auditTrail, restatement.
proxy       : proxyRegression.
"""

from .calculation import calculateIndex, rollSchedule, backtestIndex
from .audit import auditTrail, restatement, _RESTATEMENT_COUNTER
from .proxy import proxyRegression

__all__ = [
    'calculateIndex', 'rollSchedule', 'backtestIndex',
    'auditTrail', 'restatement',
    'proxyRegression',
]
