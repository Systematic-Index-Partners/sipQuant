"""Audit trail and restatement records."""

import hashlib

import numpy as np

_RESTATEMENT_COUNTER = [0]


def auditTrail(calculationResults, indexSpec):
    """Create an IOSCO-aligned audit record for an index calculation.

    Parameters
    ----------
    calculationResults : dict
        Output of calculateIndex.
    indexSpec : dict
        IndexSpec dict with 'name', 'version' and 'constituents'.

    Returns
    -------
    dict
        timestamp : today's date as YYYY-MM-DD.
        indexName : index name.
        version : index version.
        calculationDate : date of the calculation.
        indexValue : calculated value.
        constituentDetail : list of dicts with 'constituent', 'vwap', 'weight'.
        dataSourcesUsed : list of constituents.
        methodologyVersion : index version.
        checksum : SHA-256 hex digest of str(indexValue) + str(version).
    """
    indexValue = calculationResults['indexValue']
    version = indexSpec['version']
    return {
        'timestamp': str(np.datetime64('today', 'D')),
        'indexName': indexSpec['name'],
        'version': version,
        'calculationDate': calculationResults['calculationDate'],
        'indexValue': indexValue,
        'constituentDetail': [
            {
                'constituent': c,
                'vwap': calculationResults['constituentValues'].get(c, 0.0),
                'weight': calculationResults['constituentWeights'].get(c, 0.0),
            }
            for c in indexSpec['constituents']
        ],
        'dataSourcesUsed': list(indexSpec['constituents']),
        'methodologyVersion': version,
        'checksum': hashlib.sha256((str(indexValue) + str(version)).encode('utf-8')).hexdigest(),
    }


def restatement(originalRecord, correctedValue, reason, analystId):
    """Record an index restatement.

    Parameters
    ----------
    originalRecord : dict
        Audit record containing 'indexValue'.
    correctedValue : float
        Corrected index value.
    reason : str
        Explanation for the restatement.
    analystId : str
        Identifier of the authorising analyst.

    Returns
    -------
    dict
        originalValue : value being replaced.
        correctedValue : replacement value.
        delta : correctedValue minus originalValue.
        reason : explanation.
        analystId : authorising analyst.
        timestamp : today's date as YYYY-MM-DD.
        restatementId : sequential integer, not persistent across sessions.
    """
    _RESTATEMENT_COUNTER[0] += 1
    originalValue = float(originalRecord['indexValue'])
    correctedValue = float(correctedValue)
    return {
        'originalValue': originalValue,
        'correctedValue': correctedValue,
        'delta': correctedValue - originalValue,
        'reason': str(reason),
        'analystId': str(analystId),
        'timestamp': str(np.datetime64('today', 'D')),
        'restatementId': _RESTATEMENT_COUNTER[0],
    }
