"""
sipQuant.physical.incoterms: Incoterms 2020 terms and named-place rules.

The same terms and grouping the sipglobally.com order forms use. For origin
terms the named place is in the origin country, otherwise in the destination
country. For sea terms the named place must be a seaport.

costSplit gives the default cost and risk split by leg, a first pass at who
pays what, from
https://sipglobally.com/tools/incoterms-cost-split/. Convention: the FCA
named place is the seller's export terminal, not the seller's premises, and
the carriage contract carries destination terminal charges for CPT and CIP
but not for CFR and CIF. The sale contract and the carriage contract govern.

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
costSplit    : Default cost and risk split by leg for a term.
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

_LEGS = (
    ('loading', "Loading at seller's premises"),
    ('exportClearance', 'Export clearance'),
    ('preCarriage', 'Haulage to export terminal'),
    ('originTerminal', 'Origin terminal handling and loading on board'),
    ('mainCarriage', 'Main carriage'),
    ('insurance', 'Cargo insurance'),
    ('destinationTerminal', 'Destination terminal handling'),
    ('onCarriage', 'Haulage to named destination'),
    ('importClearance', 'Import clearance'),
    ('dutyTax', 'Import duty and taxes'),
    ('unloading', 'Unloading at named destination'),
)

_BUYER_PAYS = {
    'loading': ('EXW',),
    'exportClearance': ('EXW',),
    'preCarriage': ('EXW',),
    'originTerminal': ('EXW', 'FCA', 'FAS'),
    'mainCarriage': ('EXW', 'FCA', 'FAS', 'FOB'),
}

_SELLER_PAYS = {
    'insurance': ('CIF', 'CIP', 'DAP', 'DPU', 'DDP'),
    'destinationTerminal': ('CPT', 'CIP', 'DAP', 'DPU', 'DDP'),
    'onCarriage': ('CPT', 'CIP', 'DAP', 'DPU', 'DDP'),
    'importClearance': ('DDP',),
    'dutyTax': ('DDP',),
    'unloading': ('DPU',),
}

_RISK_AFTER = {
    'EXW': None, 'FCA': 'preCarriage', 'FAS': 'preCarriage', 'FOB': 'originTerminal',
    'CFR': 'originTerminal', 'CIF': 'originTerminal', 'CPT': 'preCarriage',
    'CIP': 'preCarriage', 'DAP': 'onCarriage', 'DPU': 'unloading', 'DDP': 'onCarriage',
}

_RISK_POINT = {
    'EXW': "When the goods are placed at the buyer's disposal at the seller's premises, not loaded.",
    'FCA': "When the goods are handed to the buyer's carrier at the named place.",
    'FAS': 'When the goods are placed alongside the vessel at the port of shipment.',
    'FOB': 'When the goods are on board the vessel at the port of shipment.',
    'CFR': 'When the goods are on board the vessel at the port of shipment.',
    'CIF': 'When the goods are on board the vessel at the port of shipment.',
    'CPT': 'When the goods are handed to the first carrier.',
    'CIP': 'When the goods are handed to the first carrier.',
    'DAP': 'At the named destination, on the arriving vehicle ready for unloading.',
    'DPU': 'At the named destination, once unloaded.',
    'DDP': 'At the named destination, ready for unloading and cleared for import.',
}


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


def costSplit(term):
    """Default cost and risk split by leg for an Incoterm.

    The FCA named place is taken as the seller's export terminal. The
    carriage contract is assumed to carry destination terminal charges for
    CPT and CIP but not for CFR and CIF. Under CIF and CIP the seller must
    insure (Institute Cargo Clauses C and A minimum); under D terms the
    seller carries the risk and usually insures but is not obliged to. The
    sale contract and the carriage contract govern.

    Parameters
    ----------
    term : str
        Incoterm code (case insensitive).

    Returns
    -------
    dict with keys: term, name, riskAfter (key of the last leg at the
    seller's risk, None for EXW), riskPoint, legs (list of dicts with key,
    label, cost 'seller' or 'buyer', risk 'seller', 'buyer' or None for
    insurance), sellerPays and buyerPays (lists of leg keys).

    Examples
    --------
    >>> from sipQuant.physical import incoterms
    >>> incoterms.costSplit('FOB')['sellerPays'][-1]
    'unloading'
    """
    code = namedPlace(term)['term']
    keys = [k for k, _ in _LEGS]
    after = _RISK_AFTER[code]
    cut = keys.index(after) if after else -1
    legs = []
    for i, (key, label) in enumerate(_LEGS):
        sellerPays = code not in _BUYER_PAYS[key] if key in _BUYER_PAYS else code in _SELLER_PAYS[key]
        legs.append({
            'key': key,
            'label': label,
            'cost': 'seller' if sellerPays else 'buyer',
            'risk': None if key == 'insurance' else 'seller' if i <= cut else 'buyer',
        })
    return {
        'term': code,
        'name': INCOTERMS[code],
        'riskAfter': after,
        'riskPoint': _RISK_POINT[code],
        'legs': legs,
        'sellerPays': [g['key'] for g in legs if g['cost'] == 'seller'],
        'buyerPays': [g['key'] for g in legs if g['cost'] == 'buyer'],
    }
