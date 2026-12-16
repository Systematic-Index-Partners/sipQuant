"""
sipQuant.physical.quality: Settlement weight after moisture, foreign matter and shrink.

Port of the moisture and shrink calculator at
https://sipglobally.com/tools/moisture-shrink-calculator/.
Weight is in any one unit and price is per unit of weight. Moisture is
restated to the contract basis, foreign matter is deducted above the
allowance, then handling or drying shrink is taken off the remainder. Quality
premiums and discounts, and contract specific tolerance bands, are not
modelled.

Functions
---------
settleWeight : Settlement weight and value after moisture, foreign matter and shrink.
"""


def settleWeight(gross, moisturePct, basisMoisturePct, price=0.0, foreignPct=0.0,
                 foreignAllowPct=0.0, shrinkPct=0.0, creditDry=False):
    """Settlement weight and value after moisture, foreign matter and shrink.

    moistureFactor = (1 - moisturePct / 100) / (1 - basisMoisturePct / 100),
    capped at 1 unless creditDry. Foreign matter above the allowance is
    deducted from the moisture adjusted weight, then shrink from what remains.

    Parameters
    ----------
    gross : float
        Gross weight, in any unit.
    moisturePct : float
        Actual moisture in percent, from 0 up to but not including 100.
    basisMoisturePct : float
        Contract basis moisture in percent, from 0 up to but not including 100.
    price : float
        Price per unit of weight.
    foreignPct : float
        Actual foreign matter in percent.
    foreignAllowPct : float
        Foreign matter allowance in percent.
    shrinkPct : float
        Handling or drying loss in percent.
    creditDry : bool
        Credit cargo drier than the basis with extra weight (default False).

    Returns
    -------
    dict with keys: moistureFactor, moistureDeduction, foreignDeduction,
    shrinkDeduction, totalDeduction, deductionPct (None when gross is 0),
    settlementWeight, grossValue, settlementValue, priceAdjustment,
    effectivePrice (None when gross is 0).

    Examples
    --------
    >>> from sipQuant.physical import quality
    >>> round(quality.settleWeight(100, 16, 14, 300, 2.5, 2, 0.5)['settlementWeight'], 3)
    94.919
    """
    if not (0 <= moisturePct < 100 and 0 <= basisMoisturePct < 100):
        raise ValueError('moisturePct and basisMoisturePct must be in [0, 100).')
    if min(gross, foreignPct, foreignAllowPct, shrinkPct) < 0:
        raise ValueError('gross and the percentages must be >= 0.')
    mf = (1 - moisturePct / 100) / (1 - basisMoisturePct / 100)
    if not creditDry:
        mf = min(1, mf)
    w1 = gross * mf
    foreignDeduction = w1 * max(0, foreignPct - foreignAllowPct) / 100
    w2 = w1 - foreignDeduction
    shrinkDeduction = w2 * shrinkPct / 100
    settlement = w2 - shrinkDeduction
    total = gross - settlement
    grossValue = gross * price
    settlementValue = settlement * price
    return {
        'moistureFactor': mf,
        'moistureDeduction': gross * (1 - mf),
        'foreignDeduction': foreignDeduction,
        'shrinkDeduction': shrinkDeduction,
        'totalDeduction': total,
        'deductionPct': total / gross * 100 if gross else None,
        'settlementWeight': settlement,
        'grossValue': grossValue,
        'settlementValue': settlementValue,
        'priceAdjustment': settlementValue - grossValue,
        'effectivePrice': settlementValue / gross if gross else None,
    }
