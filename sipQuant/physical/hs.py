"""
sipQuant.physical.hs: Harmonized System codes and shipping notes by commodity.

The data behind https://sipglobally.com/tools/hs-code-lookup/, bundled with
the package. Codes are HS headings and subheadings at six digits or fewer.
National tariff lines and duty rates are not included: confirm them with the
importing country's customs authority.

Functions
---------
records : All commodity records.
lookup  : One record by commodity code, slug or name.
search  : Records matching a free-text query.
classes : Commodity class names.
"""

import json
from functools import lru_cache
from pathlib import Path

REFERENCE_URL = 'https://sipglobally.com/reference/{slug}/'


@lru_cache(maxsize=1)
def _load():
    return tuple(json.loads((Path(__file__).parent / 'hs_codes.json').read_text(encoding='utf-8')))


def _withUrl(record):
    return dict(record, heading=record['hs'][0] if record['hs'] else None,
                url=REFERENCE_URL.format(slug=record['slug']))


def records():
    """All commodity records.

    Returns
    -------
    list of dict, each with keys: name, code, slug, className, hs (list of
    [code, description]), heading (the first hs pair), packing, loading,
    contract, regulatory, url.
    """
    return [_withUrl(r) for r in _load()]


def lookup(key):
    """One record by commodity code, slug or name (case insensitive).

    Raises
    ------
    KeyError
        If no record matches.
    """
    k = key.strip().lower()
    for r in _load():
        if k in (r['code'].lower(), r['slug'], r['name'].lower()):
            return _withUrl(r)
    raise KeyError(f"No HS record for {key!r}.")


def search(query='', className=None):
    """Records matching a free-text query.

    The query is matched case insensitively against the commodity name, code,
    class and every HS code and description.

    Parameters
    ----------
    query : str
        Text to find. Empty matches everything.
    className : str, optional
        Restrict to one commodity class.

    Returns
    -------
    list of dict, as records().

    Examples
    --------
    >>> from sipQuant.physical import hs
    >>> [r['code'] for r in hs.search('5305')][:1]
    ['ABACA']
    """
    q = query.strip().lower()
    out = []
    for r in _load():
        if className and r['className'] != className:
            continue
        text = ' '.join([r['name'], r['code'], r['className']] + [' '.join(h) for h in r['hs']]).lower()
        if q in text:
            out.append(_withUrl(r))
    return out


def classes():
    """Commodity class names, in first-seen order."""
    return list(dict.fromkeys(r['className'] for r in _load()))
