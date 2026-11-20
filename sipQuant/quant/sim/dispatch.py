"""Name-based model dispatch."""

from .diffusions import gbm, ou, levyOu, heston
from .discrete import arma, markovSwitching, garch, compoundPoisson


def simulate(model, params, nSteps, nSims):
    """Dispatcher for all simulation models.

    Parameters
    ----------
    model : str
        Model name. Supported: 'gbm', 'ou', 'levyou', 'arma',
        'markovswitching', 'garch', 'heston', 'compoundpoisson'.
    params : dict
        Keyword arguments forwarded to the selected model function
        (excluding *nSteps* and *nSims*).
    nSteps : int
        Number of time steps.
    nSims : int
        Number of simulation paths.

    Returns
    -------
    ndarray or dict
        Output of the selected model function.

    Raises
    ------
    ValueError
        If *model* is not recognised.
    """
    m = model.lower().replace('_', '').replace('-', '')
    dispatch = {
        'gbm': gbm,
        'ou': ou,
        'levyou': levyOu,
        'arma': arma,
        'markovswitching': markovSwitching,
        'garch': garch,
        'heston': heston,
        'compoundpoisson': compoundPoisson,
    }
    if m not in dispatch:
        raise ValueError(f"Unknown model '{model}'. Available: {list(dispatch.keys())}")
    return dispatch[m](nSteps=nSteps, nSims=nSims, **params)
