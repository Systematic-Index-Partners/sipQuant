"""
sipQuant.physical.landed: Landed cost of an import shipment.

Port of the landed cost calculator at
https://sipglobally.com/tools/landed-cost-calculator/.
All amounts are in one currency. Duty and VAT rates are inputs: no tariff
schedule is bundled. Excise, anti-dumping and countervailing duties, port
fees and tariff rate quotas are not modelled.

Functions
---------
landedCost : Build a landed cost from goods value, freight, insurance, duty and VAT.
"""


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
