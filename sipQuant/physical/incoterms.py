"""
sipQuant.physical.incoterms: Incoterms 2020 terms and named-place rules.

The same terms and grouping the sipglobally.com order forms use. For origin
terms the named place is in the origin country, otherwise in the destination
country. For sea terms the named place must be a seaport. No cost or risk
allocation table is modelled here: that is set by the ICC rules and the
contract, not by this library.

Constants
---------
INCOTERMS    : dict, term code to name.
ORIGIN_TERMS : tuple, terms whose named place is at origin.
SEA_TERMS    : tuple, sea and inland waterway terms.

Functions
---------
isOriginTerm : True when the named place is in the origin country.
isSeaTerm    : True when the named place must be a seaport.
namedPlace   : Which country and kind of place a term names.
"""

INCOTERMS = {
    'EXW': 'Ex Works',
    'FCA': 'Free Carrier',
    'FAS': 'Free Alongside Ship',
    'FOB': 'Free On Board',
    'CFR': 'Cost and Freight',
    'CIF': 'Cost, Insurance and Freight',
    'CPT': 'Carriage Paid To',
    'CIP': 'Carriage and Insurance Paid To',
    'DAP': 'Delivered At Place',
    'DPU': 'Delivered at Place Unloaded',
    'DDP': 'Delivered Duty Paid',
}

ORIGIN_TERMS = ('EXW', 'FCA', 'FAS', 'FOB')
SEA_TERMS = ('FAS', 'FOB', 'CFR', 'CIF')


def isOriginTerm(term):
    """True when the named place is in the origin country.

    An empty term counts as an origin term, as on the site order forms.
    """
    return not term or term.upper() in ORIGIN_TERMS


def isSeaTerm(term):
    """True when the named place must be a seaport."""
    return bool(term) and term.upper() in SEA_TERMS


def namedPlace(term):
    """Which country and kind of place a term names.

    Parameters
    ----------
    term : str
        Incoterm code (case insensitive).

    Returns
    -------
    dict with keys: term, name, country ('origin' or 'destination'),
    kind ('seaport' or 'place').

    Examples
    --------
    >>> from sipQuant.physical import incoterms
    >>> incoterms.namedPlace('CIF')['country']
    'destination'
    """
    code = term.upper()
    if code not in INCOTERMS:
        raise ValueError(f"Unknown Incoterm {term!r}. Use one of {list(INCOTERMS)}.")
    return {
        'term': code,
        'name': INCOTERMS[code],
        'country': 'origin' if isOriginTerm(code) else 'destination',
        'kind': 'seaport' if isSeaTerm(code) else 'place',
    }
