"""
Prepare orders, bids, tenders and data purchases through the SIP Global API.

Every ``prepare`` function creates an intent and returns it with a
``confirm_url``. A human opens that URL, accepts the terms and finishes the
action; nothing is placed, recorded or charged until they do. Card details
only ever enter Stripe Checkout, and orders and bids never carry payment.
Calls work without a key at tighter rate limits; a key from
https://sipglobally.com/data/ raises them and lets matching-email orders and
bids skip email verification. Keep ``poll_secret`` private: it is the only
credential that reads, cancels or collects an intent.

Functions
---------
products    : List the data plans and tender fees.
prepare_order  : Prepare a market order.
prepare_bid    : Prepare a bid on a tender.
prepare_tender : Prepare a tender (paid).
buy_data       : Prepare a data plan purchase (paid).
status      : Read the state of an intent.
cancel      : Cancel an intent that is not yet active.
wait        : Poll an intent until it leaves the awaiting states.
collect_key : Collect the API key issued by a data plan purchase.

Classes
-------
Intent : A prepared intent with its confirm URL and poll secret.
"""

import dataclasses
import datetime
import os
import time
import urllib.parse
import uuid

from . import data

_AWAITING = ('awaiting_confirmation', 'awaiting_email', 'awaiting_payment')


@dataclasses.dataclass
class Intent:
    """A prepared intent.

    Attributes
    ----------
    id : str
    type : str
        ``order``, ``bid``, ``tender`` or ``data_plan``.
    status : str
        ``awaiting_confirmation`` until the human opens ``confirm_url``.
    confirm_url : str
        Page where the human reviews, accepts the terms and finishes.
    poll_secret : str
        Credential for :func:`status`, :func:`cancel` and :func:`collect_key`.
    expires_at : str
        ISO 8601 time, 24 hours after creation.
    summary : dict
        ``title`` and ``lines`` of label and value pairs to show the human.
    amount : dict or None
        ``currency``, ``value`` and ``tax`` for paid types.
    """

    id: str
    type: str = None
    status: str = None
    confirm_url: str = None
    poll_secret: str = None
    expires_at: str = None
    summary: dict = None
    amount: dict = None


def _path(intent, tail=''):
    return f"/intents/{urllib.parse.quote(intent.id, safe='')}{tail}"


def _secret(intent, method, tail=''):
    return data._request(method, _path(intent, tail), headers={'X-Poll-Secret': intent.poll_secret},
                         require_key=False, send_key=False)


def _prepare(kind, payload):
    body = data._request('POST', '/intents', {'type': kind, 'payload': payload},
                         {'Idempotency-Key': uuid.uuid4().hex}, require_key=False)
    return Intent(**{f.name: body.get(f.name) for f in dataclasses.fields(Intent)})


def products():
    """List the data plans and tender fees.

    Returns
    -------
    list of dict
        One record per product with ``id``, ``type``, ``name`` and ``price``.
    """
    return data._request('GET', '/products', require_key=False)['products']


def prepare_order(**fields):
    """Prepare a market order (posting, counter or take).

    Parameters
    ----------
    **fields
        The order payload as the site form takes it, including ``email``.
        ``acceptTerms``, ``agreeTerms``, ``agreePrivacy``, ``confirmFull`` and
        ``digestConsent`` are ignored by the server; the human accepts on the
        confirm page.

    Returns
    -------
    Intent

    Raises
    ------
    SIPAPIError
        400 with per-field messages in ``fields``, 429 rate limited.
    """
    return _prepare('order', fields)


def prepare_bid(tender, **fields):
    """Prepare a bid on a tender.

    Parameters
    ----------
    tender : str
        Tender id.
    **fields
        The bid payload as the site form takes it, including ``email``.

    Returns
    -------
    Intent
    """
    return _prepare('bid', {'tender': tender, **fields})


def prepare_tender(**fields):
    """Prepare a tender. The tender fee is paid on the confirm page.

    Parameters
    ----------
    **fields
        The tender payload as the site form takes it.

    Returns
    -------
    Intent
        ``amount`` holds the tender fee (USD 450 buy, 350 sell, plus tax).
    """
    return _prepare('tender', fields)


def buy_data(plan, email):
    """Prepare a data plan purchase. Payment is on the Stripe Checkout page.

    Parameters
    ----------
    plan : str
        ``'annual'`` or ``'monthly'``.
    email : str
        Address the key is issued to.

    Returns
    -------
    Intent
        Once active, collect the key with :func:`collect_key`.
    """
    return _prepare('data_plan', {'plan': plan, 'email': email})


def status(intent):
    """Read the state of an intent.

    Parameters
    ----------
    intent : Intent
        Needs ``id`` and ``poll_secret``.

    Returns
    -------
    dict
        ``id``, ``type``, ``status``, ``expires_at`` and ``result``. Status is
        one of ``awaiting_confirmation``, ``awaiting_email``, ``awaiting_payment``,
        ``active``, ``declined``, ``expired`` or ``cancelled``. ``result`` is
        filled when active: ``order_id`` or ``engagement_id``, ``bid_id``,
        ``tender_id``, or ``key_id`` and ``key_ready``.

    Raises
    ------
    SIPAPIError
        401 without a poll secret, 404 when it is wrong.
    """
    return _secret(intent, 'GET')


def cancel(intent):
    """Cancel an intent that is not yet active.

    Parameters
    ----------
    intent : Intent
        Needs ``id`` and ``poll_secret``.

    Raises
    ------
    SIPAPIError
        409 ``not_cancellable`` when the intent is active or declined.
    """
    _secret(intent, 'DELETE')


def wait(intent, timeout=900, interval=5):
    """Poll an intent until the human finishes or declines it.

    Parameters
    ----------
    intent : Intent
    timeout : float, optional
        Seconds to wait. Default 900.
    interval : float, optional
        Seconds between polls. Default 5.

    Returns
    -------
    dict
        The last :func:`status`. Check its ``status``: it is still an
        ``awaiting_*`` value when the timeout passed first.
    """
    deadline = time.monotonic() + timeout
    while True:
        current = status(intent)
        if current['status'] not in _AWAITING or time.monotonic() + interval > deadline:
            return current
        time.sleep(interval)


def collect_key(intent, save=True):
    """Collect the API key issued by a paid data plan intent, once.

    Parameters
    ----------
    intent : Intent
        A ``data_plan`` intent that is active with ``key_ready``.
    save : bool, optional
        Write the key to ``~/.config/sipquant/key`` (``$XDG_CONFIG_HOME`` when
        set) with mode 0600, where every sipQuant call finds it. A different
        key already there is first renamed to ``key.<UTC timestamp>.bak``.
        Default True.

    Returns
    -------
    dict
        ``saved`` (the file path), ``key_id`` and ``previous`` (the backup path
        or None). The key itself is never returned when saving. With
        ``save=False`` it is returned as ``api_key`` with ``key_id`` and cannot
        be collected again.

    Raises
    ------
    SIPAPIError
        409 ``not_ready`` before the key is issued, 410 ``already_collected``
        or expired.
    """
    body = _secret(intent, 'POST', '/key')
    key = body['api_key']
    if not save:
        return {'api_key': key, 'key_id': body['key_id']}
    path = data._keyFile()
    os.makedirs(os.path.dirname(path), exist_ok=True)
    previous = None
    if os.path.exists(path):
        with open(path, encoding='utf-8') as f:
            if f.read().strip() != key:
                previous = f"{path}.{datetime.datetime.now(datetime.timezone.utc):%Y%m%dT%H%M%SZ}.bak"
                os.replace(path, previous)
    with os.fdopen(os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), 'w', encoding='utf-8') as f:
        f.write(key + '\n')
    os.chmod(path, 0o600)
    return {'saved': path, 'key_id': body['key_id'], 'previous': previous}
