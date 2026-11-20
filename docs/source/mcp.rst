MCP server
==========

``sipQuant.mcp`` is a local Model Context Protocol server. It lets an LLM
client such as Claude Desktop, Claude Code or Cursor read SIP Global indices
and call the sipQuant toolkit over stdio. Importing ``sipQuant`` never needs
the ``mcp`` package: it is only loaded by this module.

Install
-------

.. code-block:: bash

   pip install "sipQuant[mcp]"

This installs the ``sipquant-mcp`` command. ``python -m sipQuant.mcp`` runs
the same server.

Access
------

The data tools use ``sq.data``, so they read ``SIP_API_KEY`` and
``SIP_API_URL`` from the environment. A key from https://sipglobally.com/data/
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

======================  ======================================================
Tool                    Purpose
======================  ======================================================
``list_indices``        Indices available to the key, with currency, unit and
                        frequency.
``get_index_history``   Dates and values of one index, with optional start and
                        end.
``get_index_summary``   Latest date and value, 1 week, 1 month, 3 month and
                        1 year percentage changes, 52 week high and low,
                        observation count.
``index_risk``          Annualised volatility, VaR, CVaR, maximum drawdown and
                        Sortino of an index between start and end.
``convert_mass``        Convert a quantity between mass units.
``restate_price``       Restate a price per unit into other mass units.
``load_container``      Size a container load of identical packages.
``landed_cost``         Landed cost from goods, freight, insurance, duty, VAT.
``hs_lookup``           One commodity's HS record by code, slug or name.
``hs_search``           Free text search of the HS records.
``find_specs``          Search the spec catalog by commodity, country, class
                        or grade.
``incoterm_info``       Named place country, sea only rule and name of an
                        Incoterm.
``black_scholes``       European option price and Greeks.
``implied_vol``         Implied volatility from an option price.
``commodity_swap``      Fixed for floating swap NPV.
======================  ======================================================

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
