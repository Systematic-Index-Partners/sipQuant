"""Commodity structured products: collars, participating forwards, collared swaps, knock-out forwards and accumulators."""

from .collars import threeWayCollar, participatingForward, collaredSwap
from .montecarlo import knockOutForward, accumulator
