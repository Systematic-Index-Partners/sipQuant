desk: orders, bids, tenders and data purchases
===============================================

``sq.desk`` lets code, and through ``sipquant-mcp`` an AI assistant, prepare
an order, a bid, a tender or a data plan purchase on SIP Global. Every
function creates an *intent* and returns a ``confirm_url``. A human opens
that URL, accepts the terms and finishes the action. Nothing is placed,
recorded or charged until then. Card details only ever enter Stripe
Checkout, and orders and bids never carry payment: SIP Global is an arranger
and credit facilitator and never holds purchase money.

Access
------

A key is optional. Unkeyed calls are limited to 5 new intents per 10 minutes
per IP; a key allows 30 per 10 minutes. The key is resolved as for
``sq.data``: ``key`` argument, ``SIP_API_KEY``, then
``~/.config/sipquant/key`` (``$XDG_CONFIG_HOME/sipquant/key`` when set). When
the payload email of an order or bid matches the key's email, email
verification is skipped; the human still opens the confirm page.

Agents never send ``acceptTerms``, ``agreeTerms``, ``agreePrivacy``,
``confirmFull`` or ``digestConsent``. The server strips them and the human
ticks them on the confirm page.

Workflow
--------

.. code-block:: python

   import sipQuant as sq

   intent = sq.desk.prepare_order(side='sell', email='me@example.com', ...)
   print(intent.summary['title'], intent.confirm_url)
   result = sq.desk.wait(intent)
   if result['status'] == 'active':
       print(result['result'])

Intents expire 24 hours after creation. Every ``prepare`` call sends a fresh
``Idempotency-Key``, so a retried request never creates a second intent.
``poll_secret`` is the only credential that reads, cancels or collects an
intent: keep it private.

Data plans
----------

.. code-block:: python

   intent = sq.desk.buy_data('annual', 'me@example.com')
   print(intent.confirm_url)
   if sq.desk.wait(intent)['status'] == 'active':
       print(sq.desk.collect_key(intent))

``collect_key`` writes the key to ``~/.config/sipquant/key`` with mode 0600,
where every sipQuant call finds it, and returns only ``saved`` (the path),
``key_id`` and ``previous``. It works once per purchase; the key is also
emailed.

If a different key is already saved, it is first renamed to
``key.<UTC timestamp>.bak`` (mode 0600) and ``previous`` holds that path,
otherwise ``previous`` is None. A stale saved key only affects creating
intents: ``status``, ``cancel``, ``wait`` and ``collect_key`` authenticate with
the poll secret alone and never send the key.

Calling ``collect_key`` before the key is issued raises ``SIPAPIError`` with
status 409 and code ``not_ready``; try again once ``status`` shows ``key_ready``.
A second call raises 410 ``already_collected``.

Statuses
--------

=========================  ===================================================
Status                     Meaning
=========================  ===================================================
``awaiting_confirmation``  The human has not opened the confirm page yet
``awaiting_email``         A verification link was emailed to the payload email
``awaiting_payment``       Stripe Checkout is open
``active``                 Done. ``result`` holds ``order_id`` or
                           ``engagement_id``, ``bid_id``, ``tender_id``, or
                           ``key_id`` and ``key_ready``
``declined``               The human declined
``expired``                Not confirmed within 24 hours
``cancelled``              Cancelled with ``cancel``
=========================  ===================================================

``cancel`` raises ``SIPAPIError`` with status 409 and code ``not_cancellable``
when the intent is ``active`` or ``declined``.

API
---

.. automodule:: sipQuant.desk
