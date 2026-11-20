"""Index value calculation, roll scheduling and backtesting."""

import numpy as np


def calculateIndex(tradeRecords, indexSpec, calculationDate):
    """Calculate the index value for a given date.

    Trades dated on or before ``calculationDate`` whose ``grade`` is a
    constituent are aggregated into a volume-weighted average price per
    constituent, then combined with the specified weights.

    Parameters
    ----------
    tradeRecords : list of dict
        TradeRecord dicts with keys 'date', 'price', 'volume' and 'grade'.
    indexSpec : dict
        IndexSpec dict with keys 'constituents', 'weightsMethod' ('equal',
        'volume', 'liquidity' or 'custom', which falls back to equal) and
        'name', 'version', optionally 'methodology'.
    calculationDate : comparable
        Only trades on or before this date are included.

    Returns
    -------
    dict
        indexValue : weighted sum of constituent VWAPs.
        constituentValues : VWAP per constituent, 0.0 when it has no trades.
        constituentWeights : weight applied to each constituent.
        nTrades : number of trades used.
        calculationDate : the input date.
        methodology : 'methodology' or 'rollRule' from indexSpec, else 'not_specified'.
    """
    constituents = indexSpec['constituents']
    methodology = indexSpec.get('methodology', indexSpec.get('rollRule', 'not_specified'))
    filtered = [t for t in tradeRecords if t['date'] <= calculationDate and t['grade'] in constituents]

    prices, volumes = {}, {}
    for c in constituents:
        trades = [t for t in filtered if t['grade'] == c]
        volume = np.array([t['volume'] for t in trades])
        volumes[c] = float(volume.sum())
        prices[c] = float(np.sum(np.array([t['price'] for t in trades]) * volume) / volume.sum()) if trades else 0.0

    if indexSpec['weightsMethod'] in ('volume', 'liquidity'):
        total = sum(volumes.values())
        weights = {c: volumes[c] / total if total > 0 else 0.0 for c in constituents}
    else:
        weights = {c: 1.0 / len(constituents) if constituents else 0.0 for c in constituents}

    return {
        'indexValue': float(sum(weights[c] * prices[c] for c in constituents)),
        'constituentValues': prices,
        'constituentWeights': weights,
        'nTrades': len(filtered),
        'calculationDate': calculationDate,
        'methodology': str(methodology),
    }


def rollSchedule(indexSpec, startDate, endDate, step='monthly'):
    """Generate a roll schedule between two ordinal dates.

    Parameters
    ----------
    indexSpec : dict
        IndexSpec dict. Not used in the schedule arithmetic.
    startDate : int
        Start date as an ordinal day.
    endDate : int
        End date as an ordinal day.
    step : {'monthly', 'weekly', 'quarterly'}
        Roll frequency: 30, 7 or 91 days.

    Returns
    -------
    dict
        rollDates : list of int, every step after startDate up to endDate.
        nRolls : number of roll dates.
        step : the step used.

    Raises
    ------
    ValueError
        If ``step`` is not recognised.
    """
    stepMap = {'monthly': 30, 'weekly': 7, 'quarterly': 91}
    if step not in stepMap:
        raise ValueError(f"step must be one of {list(stepMap)}: got '{step}'.")
    rollDates = list(range(int(startDate) + stepMap[step], int(endDate) + 1, stepMap[step]))
    return {'rollDates': rollDates, 'nRolls': len(rollDates), 'step': step}


def backtestIndex(tradeRecords, indexSpec, dates):
    """Backtest index values across a list of calculation dates.

    Parameters
    ----------
    tradeRecords : list of dict
        TradeRecord dicts.
    indexSpec : dict
        IndexSpec dict.
    dates : list
        Ordered calculation dates.

    Returns
    -------
    dict
        dates : the input dates.
        indexValues : index value at each date.
        returns : log returns ln(V_t / V_{t-1}), NaN where either value is not positive.
        volatility : annualised (252 periods) standard deviation of valid log returns, NaN with fewer than two.
        maxDrawdown : largest peak-to-trough decline as a non-negative fraction.
    """
    indexValues = np.array([calculateIndex(tradeRecords, indexSpec, d)['indexValue'] for d in dates])
    prev, curr = indexValues[:-1], indexValues[1:]
    valid = (prev > 0) & (curr > 0)
    logRet = np.full(len(prev), np.nan)
    logRet[valid] = np.log(curr[valid] / prev[valid])
    peak = np.maximum.accumulate(indexValues) if len(indexValues) else indexValues
    drawdown = np.divide(peak - indexValues, peak, out=np.zeros(len(peak)), where=peak > 0)
    return {
        'dates': list(dates),
        'indexValues': indexValues,
        'returns': logRet,
        'volatility': float(np.std(logRet[valid]) * np.sqrt(252)) if valid.sum() > 1 else float('nan'),
        'maxDrawdown': float(drawdown.max(initial=0.0)),
    }
