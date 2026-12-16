"""
Client for the SIP Global REST API.

Every SIP Index is served at ``https://api.sipglobally.com/v1`` and arrives
here as a typed :class:`sipQuant.schema.PriceSeries`. Requests authenticate
with a Bearer key passed as ``key=``, read from ``SIP_API_KEY`` or read from
``~/.config/sipquant/key`` (``$XDG_CONFIG_HOME/sipquant/key`` when set); the
base URL can be overridden with ``SIP_API_URL``. Keys and plans:
https://sipglobally.com/data/. The same transport serves :mod:`sipQuant.desk`.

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
import time
import urllib.error
import urllib.parse
import urllib.request

import numpy as np

from . import schema

BASE_URL = 'https://api.sipglobally.com/v1'

_TIMEOUT = 30

_RETRIES = 2

_MAX_WAIT = 30

_RETRY_STATUSES = (502, 503, 504)

_STATUS_MESSAGES = {
    400: 'Bad request.',
    401: 'Invalid or missing API key.',
    403: 'Symbol not included in your plan.',
    404: 'Unknown symbol.',
    429: 'Rate limited. Retry later.',
}

_NO_KEY = 'No API key. Pass key=, set SIP_API_KEY or save one to ~/.config/sipquant/key. Plans and keys: https://sipglobally.com/data/.'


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
    code : str, optional
        Error slug from the API, for example ``idempotency_conflict``.
    fields : dict, optional
        Per-field validation messages of a 400.

    Attributes
    ----------
    status : int
        HTTP status code, or 0 when the request never got a response.
    message : str
    retry_after : int or None
    code : str or None
    fields : dict or None
    """

    def __init__(self, status, message, retry_after=None, code=None, fields=None):
        super().__init__(f"HTTP {status}: {message}")
        self.status = status
        self.message = message
        self.retry_after = retry_after
        self.code = code
        self.fields = fields


def _error(e):
    """Translate an ``HTTPError`` into a :class:`SIPAPIError`."""
    code = fields = None
    try:
        message = json.loads(e.read().decode('utf-8'))['error']
        if isinstance(message, dict):
            code, fields = message.get('code'), message.get('fields')
            message = message['message']
    except (ValueError, KeyError, TypeError, AttributeError):
        message = _STATUS_MESSAGES.get(e.code, e.reason)
    retry = e.headers.get('Retry-After') if e.headers else None
    retry = int(retry) if e.code == 429 and retry and retry.isdigit() else None
    return SIPAPIError(e.code, message, retry, code, fields)


def _keyFile():
    """Path of the saved API key."""
    root = os.environ.get('XDG_CONFIG_HOME') or os.path.expanduser('~/.config')
    return os.path.join(root, 'sipquant', 'key')


def _resolveKey(key):
    """The key argument, else ``SIP_API_KEY``, else the saved key file, else None."""
    if key or os.environ.get('SIP_API_KEY'):
        return key or os.environ['SIP_API_KEY']
    try:
        with open(_keyFile(), encoding='utf-8') as f:
            return f.read().strip() or None
    except OSError:
        return None


def _request(method, path, body=None, headers=None, key=None, require_key=True, send_key=True):
    """Call the API and return the decoded JSON body, or None for an empty one.

    429 is retried twice, waiting for ``Retry-After`` (at most 30 seconds).
    502, 503 and 504 are retried only for GET or when ``Idempotency-Key`` is set.
    """
    from . import __version__

    key = _resolveKey(key)
    if require_key and not key:
        raise SIPAPIError(401, _NO_KEY)
    url = os.environ.get('SIP_API_URL', BASE_URL).rstrip('/') + path
    headers = {'Accept': 'application/json', 'User-Agent': f"sipQuant/{__version__}", **(headers or {})}
    if key and send_key:
        headers['Authorization'] = f"Bearer {key}"
    payload = None
    if body is not None:
        payload = json.dumps(body).encode('utf-8')
        headers['Content-Type'] = 'application/json'
    repeatable = method == 'GET' or 'Idempotency-Key' in headers
    for attempt in range(_RETRIES + 1):
        try:
            request = urllib.request.Request(url, data=payload, headers=headers, method=method)
            with urllib.request.urlopen(request, timeout=_TIMEOUT) as response:
                raw = response.read()
            return json.loads(raw) if raw else None
        except urllib.error.HTTPError as e:
            error = _error(e)
            if attempt == _RETRIES or not (error.status == 429 or (error.status in _RETRY_STATUSES and repeatable)):
                raise error from None
            time.sleep(min(error.retry_after or 2 ** attempt, _MAX_WAIT))
        except (urllib.error.URLError, TimeoutError) as e:
            raise SIPAPIError(0, str(getattr(e, 'reason', e))) from None


def _get(path, key, params=None):
    """Authenticated GET against the API, returning the decoded JSON body."""
    return _request('GET', path + ('?' + urllib.parse.urlencode(params) if params else ''), key=key)


def catalog(key=None):
    """List the SIP Indices available to the key.

    Parameters
    ----------
    key : str, optional
        API key. Defaults to ``SIP_API_KEY``, then the saved key file.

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
        API key. Defaults to ``SIP_API_KEY``, then the saved key file.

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
