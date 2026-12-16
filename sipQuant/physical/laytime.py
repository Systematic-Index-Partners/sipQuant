"""
sipQuant.physical.laytime: Laytime, demurrage and despatch.

Port of the laytime and demurrage calculator at
https://sipglobally.com/tools/laytime-demurrage-calculator/.
Allowed laytime is cargo quantity over the loading or discharge rate. Used
time runs from notice of readiness to completion, less turn time and excepted
time. All excepted time is assumed to fall inside laytime (there is no "once
on demurrage, always on demurrage" split) and despatch is paid on all time
saved. The charterparty governs: this is a first pass, not a statement of
account.

Functions
---------
laytime : Allowed and used laytime, with demurrage or despatch.
"""


def laytime(qty, ratePerDay, elapsedHours, turnTimeHours=0.0, exceptedHours=0.0,
            demurrageRate=0.0, despatchRate=None):
    """Allowed and used laytime, with demurrage or despatch.

    allowedHours = qty / ratePerDay * 24. usedHours is elapsedHours less turn
    time and excepted time, never below zero. Time over the allowance earns
    demurrage, time saved earns despatch.

    Parameters
    ----------
    qty : float
        Cargo quantity in tonnes.
    ratePerDay : float
        Loading or discharge rate in tonnes per day, above 0.
    elapsedHours : float
        Hours from notice of readiness tendered to completion.
    turnTimeHours : float
        Turn time in hours before laytime starts.
    exceptedHours : float
        Excepted time in hours, all inside laytime.
    demurrageRate : float
        Demurrage per day.
    despatchRate : float or None
        Despatch per day. None means half the demurrage rate.

    Returns
    -------
    dict with keys: allowedHours, usedHours, overHours, savedHours,
    allowedDays, usedDays, demurrage, despatch, despatchRate, net (positive
    when the charterer owes the owner), expiresAfterHours (hours after notice
    of readiness when laytime runs out).

    Examples
    --------
    >>> from sipQuant.physical import laytime
    >>> laytime.laytime(50000, 10000, 156, 12, 24, 18000, 9000)['net']
    0.0
    """
    if despatchRate is None:
        despatchRate = demurrageRate / 2
    if ratePerDay <= 0:
        raise ValueError('ratePerDay must be > 0.')
    if min(qty, elapsedHours, turnTimeHours, exceptedHours, demurrageRate, despatchRate) < 0:
        raise ValueError('qty, hours and rates must be >= 0.')
    allowed = qty / ratePerDay * 24
    used = max(0, elapsedHours - turnTimeHours - exceptedHours)
    over = max(0, used - allowed)
    saved = max(0, allowed - used)
    demurrage = over / 24 * demurrageRate
    despatch = saved / 24 * despatchRate
    return {
        'allowedHours': allowed,
        'usedHours': used,
        'overHours': over,
        'savedHours': saved,
        'allowedDays': allowed / 24,
        'usedDays': used / 24,
        'demurrage': demurrage,
        'despatch': despatch,
        'despatchRate': despatchRate,
        'net': demurrage - despatch,
        'expiresAfterHours': turnTimeHours + exceptedHours + allowed,
    }
