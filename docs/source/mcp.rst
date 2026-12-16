MCP server
==========

``sipQuant.mcp`` is a local Model Context Protocol server. It lets an LLM
client such as Claude Desktop, Claude Code or Cursor read SIP Global indices,
call the sipQuant toolkit and prepare orders, bids, tenders and data purchases
for the user to confirm, over stdio. Importing ``sipQuant`` never needs
the ``mcp`` package: it is only loaded by this module.

Install
-------

.. code-block:: bash

   pip install "sipQuant[mcp]"

This installs the ``sipquant-mcp`` command. ``python -m sipQuant.mcp`` runs
the same server.

Access
------

The data tools use ``sq.data``, so they read ``SIP_API_KEY`` (or
``~/.config/sipquant/key``) and ``SIP_API_URL`` from the environment. A key from https://sipglobally.com/data/
is required: without one the tools return a 401 error and no request is sent.
API errors reach the client as tool errors that carry the HTTP status and
message.

Claude Desktop
--------------

Add the server to ``claude_desktop_config.json``.

.. code-block:: json

   {
     "mcpServers": {
       "sip": {
         "command": "sipquant-mcp",
         "env": { "SIP_API_KEY": "YOUR_KEY" }
       }
     }
   }

Claude Code
-----------

.. code-block:: bash

   claude mcp add sip-local -e SIP_API_KEY=YOUR_KEY -- sipquant-mcp

Tools
-----

All dates are ``YYYY-MM-DD``. Every tool returns JSON.

==========================  ======================================================
Tool                        Purpose
==========================  ======================================================
``list_indices``            Indices available to the key, with currency, unit and
                            frequency.
``get_index_history``       Dates and values of one index, with optional start and
                            end.
``get_index_summary``       Latest date and value, 1 week, 1 month, 3 month and
                            1 year percentage changes, 52 week high and low,
                            observation count.
``index_risk``              Annualised volatility, VaR, CVaR, maximum drawdown and
                            Sortino of an index between start and end.
``convert_mass``            Convert a quantity between mass units.
``restate_price``           Restate a price per unit into other mass units.
``load_container``          Size a container load of identical packages.
``landed_cost``             Landed cost from goods, freight, insurance, duty, VAT.
``hs_lookup``               One commodity's HS record by code, slug or name.
``hs_search``               Free text search of the HS records.
``find_specs``              Search the spec catalog by commodity, country, class
                            or grade.
``incoterm_info``           Named place country, sea only rule and name of an
                            Incoterm.
``incoterm_cost_split``      Default cost and risk split by leg for an Incoterm.
``settle_weight``           Settlement weight after moisture, foreign matter, shrink.
``laytime_demurrage``       Laytime, demurrage and despatch.
``black_scholes``           European option price and Greeks.
``implied_vol``             Implied volatility from an option price.
``commodity_swap``          Fixed for floating swap NPV.
``list_products``           Data plans and tender fees with prices.
``prepare_order``           Prepare a market order. Returns a confirm_url.
``prepare_bid``             Prepare a bid on a tender. Returns a confirm_url.
``prepare_tender``          Prepare a tender (fee paid on the confirm page).
``start_data_checkout``     Start a data plan purchase. Returns a confirm_url.
``get_intent_status``       State of an intent from its id and poll_secret.
``collect_data_key``        Save the purchased API key to a file, once. The key
                            is never returned.
==========================  ======================================================

Preparing trades
----------------

``sipquant-mcp`` is no longer read-only. The ``prepare_*`` tools and
``start_data_checkout`` create an intent through :doc:`desk` and return a
``confirm_url`` and a ``poll_secret``. Nothing is placed, recorded or charged
until the user opens the ``confirm_url``, accepts the terms and, for paid
types, pays on Stripe Checkout. The server instructions tell the assistant to
always show the ``confirm_url`` and never to say anything is placed until
``get_intent_status`` reports ``active``. Orders and bids never carry
payment. Unkeyed use is allowed at lower rate limits.

Hosted server
-------------

SIP Global also runs a hosted MCP server at ``https://api.sipglobally.com/mcp``
(Streamable HTTP, ``Authorization: Bearer <key>``). Nothing
is installed. Connect it from Claude Code with
``claude mcp add --transport http sip https://api.sipglobally.com/mcp --header "Authorization: Bearer $SIP_API_KEY"``.
It covers the data plus qualitative reference:

* ``list_indices``
* ``get_index_history``
* ``get_index_summary``
* ``search_markets``: search the spec catalog
* ``get_commodity_profile``: summary, grading, locations and timing for a
  commodity

``sipquant-mcp`` runs locally and adds the sipQuant calculators and quant
tools (risk, unit conversion, container loads, landed cost, HS codes,
Incoterms, options and swaps) on top of the same index data. Connect both if
you want the hosted reference and the local calculators in one client.

The local ``find_specs`` and the hosted ``search_markets`` overlap on purpose:
the local one works offline from the installed package.
