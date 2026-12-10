"""
sipQuant.physical.landed: Landed cost of an import shipment.

Port of the landed cost calculator at
https://sipglobally.com/tools/landed-cost-calculator/.
All amounts are in one currency. Duty and VAT rates are inputs: no tariff
schedule is bundled. Excise, anti-dumping and countervailing duties, port
fees and tariff rate quotas are not modelled.

Functions
---------
chain : Ordered stage chain of additive costs and proportional rates.
landedCost : Build a landed cost from goods value, freight, insurance, duty and VAT.
"""

import numpy as np


def landedCost(price, qty, freight=0.0, insurance=0.0, originCharges=0.0,
               destinationCharges=0.0, dutyPct=0.0, vatPct=0.0, basis='cif'):
    """Build a landed cost from goods value, freight, insurance, duty and VAT.

    goods = price * qty, fob = goods + originCharges,
    cif = fob + freight + insurance. Duty is charged on the customs value
    (fob or cif per basis). VAT is charged on cif + duty. Destination charges
    are added after tax.

    Parameters
    ----------
    price : float
        Price per unit of quantity.
    qty : float
        Quantity.
    freight : float
        Main carriage cost.
    insurance : float
        Cargo insurance cost.
    originCharges : float
        Export side charges up to loading.
    destinationCharges : float
        Charges after arrival (handling, haulage, broker).
    dutyPct : float
        Import duty rate in percent.
    vatPct : float
        VAT or GST rate in percent.
    basis : str
        Customs valuation basis, 'cif' (default) or 'fob'.

    Returns
    -------
    dict with keys: goods, fob, cif, customsValue, duty, vatBase, vat,
    destination, total, perUnit (None when qty is 0), upliftPct (None when
    goods is 0).

    Examples
    --------
    >>> from sipQuant.physical import landed
    >>> landed.landedCost(2400, 20, 1800, 120, 0, 900, 5, 0)['total']
    53316.0
    """
    if basis not in ('cif', 'fob'):
        raise ValueError("basis must be 'cif' or 'fob'.")
    goods = price * qty
    fob = goods + originCharges
    cif = fob + freight + insurance
    customs = fob if basis == 'fob' else cif
    duty = customs * dutyPct / 100
    vatBase = cif + duty
    vat = vatBase * vatPct / 100
    total = cif + duty + vat + destinationCharges
    return {
        'goods': goods,
        'fob': fob,
        'cif': cif,
        'customsValue': customs,
        'duty': duty,
        'vatBase': vatBase,
        'vat': vat,
        'destination': destinationCharges,
        'total': total,
        'perUnit': total / qty if qty > 0 else None,
        'upliftPct': (total / goods - 1) * 100 if goods > 0 else None,
    }


def chain(value, adds, rates, inverse=False):
    """Apply an ordered chain of stages, each mapping x to (x + a_i) * (1 + r_i).

    Forward, value is the origin value x_0 and x_i = (x_(i-1) + a_i) * (1 + r_i).
    Inverse, value is the destination value y_n and
    y_(i-1) = y_i / (1 + r_i) - a_i. Both directions return the stage values
    ordered origin to destination, so chain(chain(v, a, r)[-1], a, r, True)[0]
    recovers v.

    Parameters
    ----------
    value : float or array-like
        Origin value (forward) or destination value (inverse). May be a time
        series.
    adds : sequence of float or array-like
        Additive amount a_i of each stage, length n.
    rates : sequence of float or array-like
        Proportional rate r_i of each stage, length n.
    inverse : bool
        Solve from the destination value back to the origin value.

    Returns
    -------
    list of n + 1 numpy values (scalars or arrays, broadcast against value,
    adds and rates): [x_0, ..., x_n] forward, [y_0, ..., y_n] inverse.

    Raises
    ------
    ValueError
        If adds and rates differ in length.

    Examples
    --------
    >>> from sipQuant.physical import landed
    >>> [round(float(x), 6) for x in landed.chain(100.0, [10.0, 5.0], [0.1, 0.0])]
    [100.0, 121.0, 126.0]
    """
    if len(adds) != len(rates):
        raise ValueError(f"adds and rates must have the same length: got {len(adds)} and {len(rates)}.")
    stages = [np.asarray(value, dtype=float)]
    if inverse:
        for a, r in zip(reversed(adds), reversed(rates)):
            stages.append(stages[-1] / (1 + np.asarray(r, dtype=float)) - np.asarray(a, dtype=float))
        return stages[::-1]
    for a, r in zip(adds, rates):
        stages.append((stages[-1] + np.asarray(a, dtype=float)) * (1 + np.asarray(r, dtype=float)))
    return stages
