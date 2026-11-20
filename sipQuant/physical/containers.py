"""
sipQuant.physical.containers: Shipping container load sizing.

Port of the container loading calculator at
https://sipglobally.com/tools/container-loading-calculator/.
Box dimensions are internal, in millimetres. Payload is in kilograms.

Constants
---------
CONTAINERS : dict, container code to name, internal l/w/h (mm) and payload (kg).

Functions
---------
loadContainer : Size a load of identical packages for one container type.
"""

import math

CONTAINERS = {
    '20gp': {'name': '20ft general purpose', 'l': 5898, 'w': 2352, 'h': 2393, 'pay': 28200},
    '40gp': {'name': '40ft general purpose', 'l': 12032, 'w': 2352, 'h': 2393, 'pay': 26680},
    '40hc': {'name': '40ft high cube', 'l': 12032, 'w': 2352, 'h': 2698, 'pay': 26460},
    '20rf': {'name': '20ft reefer', 'l': 5449, 'w': 2290, 'h': 2244, 'pay': 27400},
    '40rh': {'name': '40ft high cube reefer', 'l': 11577, 'w': 2286, 'h': 2249, 'pay': 27700},
}


def loadContainer(length, width, height, grossKg, container='40hc', maxLayers=0, lossPct=0.0):
    """Size a load of identical packages for one container type.

    Packages are placed in a single orientation per layer (the better of the
    two floor rotations), stacked to the box height or maxLayers.

    Parameters
    ----------
    length : float
        Package length in cm.
    width : float
        Package width in cm.
    height : float
        Package height in cm.
    grossKg : float
        Gross weight of one package in kg.
    container : str
        Key of CONTAINERS. Default '40hc'.
    maxLayers : int
        Stacking limit. 0 means no limit.
    lossPct : float
        Stowage loss in percent of the volume count, capped at 90.

    Returns
    -------
    dict with keys: container, perLayer, layers, byVolume, byWeight, units,
    netKg, cubePct, payloadPct, limit ('weight', 'volume', 'balanced' or
    'incomplete'), unusedUnits (weight limited), shortKg (volume limited).

    Examples
    --------
    >>> from sipQuant.physical import containers
    >>> containers.loadContainer(120, 100, 120, 600, '40hc')['units']
    40
    """
    box = CONTAINERS[container]
    loss = min(lossPct, 90)
    L, W, H = box['l'] / 10, box['w'] / 10, box['h'] / 10

    perLayer = 0
    if length > 0 and width > 0:
        perLayer = max(math.floor(L / length) * math.floor(W / width),
                       math.floor(L / width) * math.floor(W / length))
    layers = math.floor(H / height) if height > 0 else 0
    if maxLayers > 0:
        layers = min(layers, math.floor(maxLayers))
    byVolume = math.floor(perLayer * layers * (1 - loss / 100))
    byWeight = math.floor(box['pay'] / grossKg) if grossKg > 0 else 0
    units = max(min(byVolume, byWeight), 0)

    unitM3 = length * width * height / 1e6
    boxM3 = box['l'] * box['w'] * box['h'] / 1e9
    net = units * grossKg

    if not units:
        limit = 'incomplete'
    elif byWeight < byVolume:
        limit = 'weight'
    elif byVolume < byWeight:
        limit = 'volume'
    else:
        limit = 'balanced'

    return {
        'container': box['name'],
        'perLayer': perLayer,
        'layers': layers,
        'byVolume': byVolume,
        'byWeight': byWeight,
        'units': units,
        'netKg': net,
        'cubePct': units * unitM3 / boxM3 * 100,
        'payloadPct': net / box['pay'] * 100,
        'limit': limit,
        'unusedUnits': byVolume - byWeight if limit == 'weight' else 0,
        'shortKg': box['pay'] - net if limit == 'volume' else 0.0,
    }
