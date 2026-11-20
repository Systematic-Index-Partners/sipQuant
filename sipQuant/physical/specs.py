"""
sipQuant.physical.specs: The SIP Global commodity spec catalog.

The commodity list is bundled with the package. The full catalog of graded,
located specs (several megabytes) is fetched from https://sipglobally.com
on first use and cached for the session.

Constants
---------
CATALOG_URL    : str, public catalog location.
TENOR_BUCKETS  : tuple, tenor bucket labels.
TENOR_MATRICES : dict, tenor class to rows of (structure, cells), 'T' quoted, 'R' on request.

Functions
---------
commodities : Commodities with class and grade count (bundled).
catalog     : Full spec catalog (fetched).
findSpecs   : Filter catalog entries by commodity, country, class or grade.
spec        : One catalog entry by slug or serial.
tenors      : Tenor coverage for a spec or a tenor class.
"""

import json
import os
import urllib.request
from functools import lru_cache
from pathlib import Path

CATALOG_URL = 'https://sipglobally.com/specs/catalog.json'

TENOR_BUCKETS = ('Prompt', '1-3M', '3-6M', '6-12M', '12M+')

TENOR_MATRICES = {
    'physical': (
        ('Spot Cash', 'TTRRR'),
        ('Physical Delivered', 'TTTRR'),
        ('Forward', 'RTTTR'),
        ('Floor & Cap', 'RRRRR'),
        ('Fixed Price', 'RRRRR'),
        ('Storage & Rental', 'RRRRR'),
    ),
    'hay-rental': (
        ('Spot Cash', 'TTRRR'),
        ('Physical Delivered', 'TTRRR'),
        ('Forward', 'RTTRR'),
        ('Floor & Cap', 'RRRRR'),
        ('Fixed Price', 'RRRRR'),
        ('Storage & Rental', 'TTTRR'),
    ),
}

_TIMEOUT = 60


@lru_cache(maxsize=1)
def _commodities():
    return json.loads((Path(__file__).parent / 'commodities.json').read_text(encoding='utf-8'))


def commodities(className=None):
    """Commodities with class and grade count.

    Parameters
    ----------
    className : str, optional
        Restrict to one class name.

    Returns
    -------
    list of dict, each with keys: code, name, slug, className, grades.
    """
    keys = ('code', 'name', 'slug', 'className', 'grades')
    rows = [dict(zip(keys, row)) for row in _commodities()['commodities']]
    return [r for r in rows if className is None or r['className'] == className]


@lru_cache(maxsize=4)
def catalog(url=None):
    """Full spec catalog.

    Parameters
    ----------
    url : str, optional
        Defaults to env var SIP_CATALOG_URL, then CATALOG_URL.

    Returns
    -------
    dict with keys: generated, tenorBuckets, tenorMatrices, classes, entries.
    Each entry has slug, serial, classCode, className, commodityCode,
    commodity, grade, gradeCode, gradeLabel, gradeMeaning, descriptor,
    country, countryCode, subdivision, locationCode, region, display,
    currency, unit, market, disclaimer, tandc.
    """
    from .. import __version__

    target = url or os.environ.get('SIP_CATALOG_URL', CATALOG_URL)
    request = urllib.request.Request(target, headers={
        'Accept': 'application/json',
        'User-Agent': f"sipQuant/{__version__}",
    })
    with urllib.request.urlopen(request, timeout=_TIMEOUT) as response:
        return json.load(response)


def findSpecs(commodity=None, country=None, className=None, grade=None, entries=None):
    """Filter catalog entries.

    Matching is case insensitive. commodity matches the commodity code or
    name, country the ISO code or name, className the class code or name,
    grade the grade code or label.

    Parameters
    ----------
    commodity, country, className, grade : str, optional
        Filters, matched case insensitively.
    entries : list, optional
        Entries to filter. Defaults to catalog()['entries'].

    Returns
    -------
    list of dict, matching entries.
    """
    rows = catalog()['entries'] if entries is None else entries
    tests = [
        (commodity, ('commodityCode', 'commodity')),
        (country, ('countryCode', 'country')),
        (className, ('classCode', 'className')),
        (grade, ('gradeCode', 'gradeLabel', 'grade')),
    ]
    tests = [(v.lower(), keys) for v, keys in tests if v]
    return [e for e in rows
            if all(any(str(e.get(k) or '').lower() == v for k in keys) for v, keys in tests)]


def spec(key, entries=None):
    """One catalog entry by slug or serial.

    Raises
    ------
    KeyError
        If no entry matches.
    """
    rows = catalog()['entries'] if entries is None else entries
    k = key.strip().lower()
    for e in rows:
        if k in (e['slug'].lower(), e['serial'].lower()):
            return e
    raise KeyError(f"No spec for {key!r}.")


def tenors(entry='physical'):
    """Tenor coverage for a spec or a tenor class.

    Parameters
    ----------
    entry : dict or str
        A catalog entry, or a tenor class ('physical' or 'hay-rental').

    Returns
    -------
    list of dict, one per structure, with keys: structure, quoted (list of
    buckets traded or quoted), onRequest (list of buckets priced on request).

    Examples
    --------
    >>> from sipQuant.physical import specs
    >>> specs.tenors('physical')[2]['quoted']
    ['1-3M', '3-6M', '6-12M']
    """
    tenorClass = entry if isinstance(entry, str) else entry['market']['tenorClass']
    return [{
        'structure': structure,
        'quoted': [b for b, c in zip(TENOR_BUCKETS, cells) if c == 'T'],
        'onRequest': [b for b, c in zip(TENOR_BUCKETS, cells) if c == 'R'],
    } for structure, cells in TENOR_MATRICES[tenorClass]]
