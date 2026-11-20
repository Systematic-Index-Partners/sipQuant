"""Shared ADAM optimiser with forward-difference gradients."""

import numpy as np


def _adam(loss, params, project, maxIter, lr=0.001, h=1e-5):
    """Minimise ``loss`` from ``params``, applying ``project`` after every step."""
    params = np.array(params, dtype=float)
    m = np.zeros_like(params)
    v = np.zeros_like(params)
    for step in range(1, maxIter + 1):
        base = loss(params)
        grad = np.empty_like(params)
        for i in range(len(params)):
            shifted = params.copy()
            shifted[i] += h
            grad[i] = (loss(shifted) - base) / h
        m = 0.9 * m + 0.1 * grad
        v = 0.999 * v + 0.001 * grad ** 2
        params = project(params - lr * (m / (1 - 0.9 ** step)) / (np.sqrt(v / (1 - 0.999 ** step)) + 1e-8))
    return params
