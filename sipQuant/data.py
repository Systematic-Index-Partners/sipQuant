"""
Client for the SIP Global REST API.

Every SIP Index is served at ``https://api.sipglobally.com/v1`` and arrives
here as a typed :class:`sipQuant.schema.PriceSeries`. Requests authenticate
with a Bearer key passed as ``key=`` or read from ``SIP_API_KEY``; the base
URL can be overridden with ``SIP_API_URL``. Keys and plans:
https://sipglobally.com/data/.

Functions
---------
catalog : List the indices available to the key.
fetch   : Download one index history as a PriceSeries.

Classes
-------
SIPAPIError : HTTP error returned by the API.
"""

import json
import os
import urllib.error
import urllib.parse
import urllib.request

import numpy as np

from . import schema

BASE_URL = 'https://api.sipglobally.com/v1'

_TIMEOUT = 30

_STATUS_MESSAGES = {
    400: 'Bad request.',
    401: 'Invalid or missing API key.',
    403: 'Symbol not included in your plan.',
    404: 'Unknown symbol.',
    429: 'Rate limited. Retry later.',
}

_NO_KEY = 'No API key. Pass key= or set SIP_API_KEY. Plans and keys: https://sipglobally.com/data/.'


class SIPAPIError(Exception):
    """Error returned by the SIP Global API.

    Parameters
    ----------
    status : int
        HTTP status code.
    message : str
        Error message from the API, or a standard description of the status.
    retry_after : int, optional
        Seconds to wait before retrying, from the ``Retry-After`` header of a 429.

    Attributes
    ----------
    status : int
    message : str
    retry_after : int or None
    """

    def __init__(self, status, message, retry_after=None):
        super().__init__(f"HTTP {status}: {message}")
        self.status = status
        self.message = message
        self.retry_after = retry_after


def _error(e):
    """Translate an ``HTTPError`` into a :class:`SIPAPIError`."""
    try:
        message = json.loads(e.read().decode('utf-8'))['error']
    except (ValueError, KeyError, TypeError, AttributeError):
        message = _STATUS_MESSAGES.get(e.code, e.reason)
    retry = e.headers.get('Retry-After') if e.headers else None
    retry = int(retry) if e.code == 429 and retry and retry.isdigit() else None
    return SIPAPIError(e.code, message, retry)


def _get(path, key, params=None):
    """Authenticated GET against the API, returning the decoded JSON body."""
    from . import __version__

    key = key or os.environ.get('SIP_API_KEY')
    if not key:
        raise SIPAPIError(401, _NO_KEY)
    url = os.environ.get('SIP_API_URL', BASE_URL).rstrip('/') + path
    if params:
        url += '?' + urllib.parse.urlencode(params)
    headers = {'Accept': 'application/json', 'Authorization': f"Bearer {key}",
               'User-Agent': f"sipQuant/{__version__}"}
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=_TIMEOUT) as response:
            return json.load(response)
    except urllib.error.HTTPError as e:
        raise _error(e) from None


def catalog(key=None):
    """List the SIP Indices available to the key.

    Parameters
    ----------
    key : str, optional
        API key. Defaults to the ``SIP_API_KEY`` environment variable.

    Returns
    -------
    list of dict
        One record per index with ``symbol``, ``name``, ``currency``,
        ``unit``, ``frequency``, ``start`` and ``end``.

    Raises
    ------
    SIPAPIError
        401 when no key is set or the key is invalid, 429 when rate limited.
    """
    return _get('/indices', key)


def fetch(symbol, start=None, end=None, key=None):
    """Download the history of one SIP Index.

    Parameters
    ----------
    symbol : str
        Index symbol, for example ``'US_VAN_TL'``. See :func:`catalog`.
    start, end : str, optional
        Inclusive date bounds, ``'YYYY-MM-DD'``.
    key : str, optional
        API key. Defaults to the ``SIP_API_KEY`` environment variable.

    Returns
    -------
    PriceSeries
        Dates as ``datetime64[D]``, values as ``float64``, ``source='SIP Global'``
        and ``market=symbol``.

    Raises
    ------
    SIPAPIError
        400 malformed request, 401 missing or invalid key, 403 symbol outside
        the plan, 404 unknown symbol, 429 rate limited (see ``retry_after``).
    """
    params = {k: v for k, v in (('start', start), ('end', end), ('format', 'json')) if v is not None}
    body = _get(f"/indices/{urllib.parse.quote(symbol, safe='')}", key, params)
    rows = body['values']
    return schema.PriceSeries(np.array([r[0] for r in rows], dtype='datetime64[D]'),
                              np.array([r[1] for r in rows], dtype=float),
                              source='SIP Global', market=symbol)
