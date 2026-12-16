"""
Local MCP server exposing SIP Global data and the sipQuant toolkit.

Speaks the Model Context Protocol over stdio so Claude Desktop, Claude Code,
Cursor and other MCP clients can call it. Requires the optional extra
(``pip install "sipQuant[mcp]"``). Data tools use :mod:`sipQuant.data` and
need ``SIP_API_KEY`` (plans: https://sipglobally.com/data/). The desk tools
prepare orders, bids, tenders and data purchases through :mod:`sipQuant.desk`;
a human finishes each one at its confirm_url. For a hosted
server with no local install, connect to https://api.sipglobally.com/mcp.

Run with the sipquant-mcp command or python -m sipQuant.mcp.

Tools
-----
list_indices, get_index_history, get_index_summary, index_risk,
convert_mass, restate_price, load_container, landed_cost, hs_lookup,
hs_search, find_specs, incoterm_info, incoterm_cost_split, settle_weight,
laytime_demurrage, black_scholes, implied_vol,
commodity_swap, list_products, prepare_order, prepare_bid, prepare_tender,
start_data_checkout, get_intent_status, collect_data_key.

Functions
---------
main : Run the server over stdio.
"""

import dataclasses
import functools
import math

import numpy as np
from mcp.server.fastmcp import FastMCP
from mcp.server.fastmcp.exceptions import ToolError

import sipQuant as sq
from sipQuant.data import SIPAPIError

INSTRUCTIONS = (
    "SIP Global publishes transparent price indices for physically settled commodity "
    "markets, and sipQuant is its toolkit for pricing, risk, physical trade logistics and "
    "preparing trades. "
    "Use list_indices to discover symbols, then get_index_history, get_index_summary or "
    "index_risk. Data tools require SIP_API_KEY and return every symbol in the plan "
    "(https://sipglobally.com/data/). "
    "Dates are YYYY-MM-DD. The calculators cover mass units, container "
    "loads, landed cost, moisture and shrink settlement, HS codes, the spec catalog, Incoterms, "
    "laytime and demurrage, options and swaps. "
    "The prepare_order, prepare_bid, prepare_tender and start_data_checkout tools do not place "
    "anything: each creates an intent and returns a confirm_url. Always show the confirm_url to "
    "the user and ask them to open it; only they can accept the terms and finish, and card "
    "details only ever go to Stripe Checkout. Keep poll_secret out of the conversation unless "
    "needed for get_intent_status. Never tell the user an order, bid, tender or purchase is "
    "placed until get_intent_status reports active. Do not send acceptTerms, agreeTerms, "
    "agreePrivacy, confirmFull or digestConsent. Orders and bids never carry payment. "
    "collect_data_key saves a purchased key to a file and never shows it."
)

DATA_NOTE = (
    "Reads the SIP Global API and requires SIP_API_KEY (plans: https://sipglobally.com/data/)."
)

server = FastMCP('sipQuant', instructions=INSTRUCTIONS)

_CHANGE_DAYS = (('change1wPct', 7), ('change1mPct', 30), ('change3mPct', 91), ('change1yPct', 365))

_SPEC_FIELDS = ('slug', 'serial', 'className', 'commodity', 'grade', 'gradeLabel', 'country',
                'countryCode', 'subdivision', 'region', 'currency', 'unit', 'market')


def _plain(obj):
    if isinstance(obj, dict):
        return {str(k): _plain(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_plain(v) for v in obj]
    if isinstance(obj, np.ndarray):
        return _plain(obj.tolist()) if obj.dtype.kind != 'M' else obj.astype('datetime64[D]').astype(str).tolist()
    if isinstance(obj, np.datetime64):
        return str(obj.astype('datetime64[D]'))
    if isinstance(obj, np.generic):
        return _plain(obj.item())
    if isinstance(obj, float) and not math.isfinite(obj):
        return None
    return obj


def _tool(description):
    def register(fn):
        @functools.wraps(fn)
        def wrapper(*args, **kwargs):
            try:
                return _plain(fn(*args, **kwargs))
            except SIPAPIError as e:
                wait = f" Retry after {e.retry_after} seconds." if e.retry_after else ''
                detail = f" {e.fields}" if e.fields else ''
                raise ToolError(f"SIP API error {e.status}: {e.message}{detail}{wait}") from None

        server.tool(description=description)(wrapper)
        return wrapper

    return register


def _series(symbol, start, end):
    series = sq.data.fetch(symbol, start=start, end=end)
    return series['dates'].astype('datetime64[D]'), series['values']


def _periodsPerYear(dates):
    return 365.25 / float(np.median(np.diff(dates).astype(int)))


def _changePct(dates, values, days):
    i = int(np.searchsorted(dates, dates[-1] - np.timedelta64(days, 'D'), side='right')) - 1
    return None if i < 0 else float((values[-1] / values[i] - 1) * 100)


@_tool(f"List the SIP Global indices available to the current key. Returns a list of objects with "
       f"symbol, name, currency, unit, frequency, start and end (YYYY-MM-DD). {DATA_NOTE}")
def list_indices() -> list[dict]:
    return sq.data.catalog()


@_tool(f"Download the history of one SIP Global index. Returns symbol, dates (YYYY-MM-DD) and values "
       f"(index level in the currency and unit shown by list_indices) as parallel lists. start and "
       f"end are optional inclusive YYYY-MM-DD bounds. {DATA_NOTE}")
def get_index_history(symbol: str, start: str | None = None, end: str | None = None) -> dict:
    dates, values = _series(symbol, start, end)
    return {'symbol': symbol, 'dates': dates, 'values': values}


@_tool(f"Summarise one SIP Global index: latest date (YYYY-MM-DD) and value, percentage changes over "
       f"1 week, 1 month, 3 months and 1 year (null when the history is too short), the high and low "
       f"of the 52 weeks ending at the latest date, and the number of observations. {DATA_NOTE}")
def get_index_summary(symbol: str) -> dict:
    dates, values = _series(symbol, None, None)
    window = dates > dates[-1] - np.timedelta64(365, 'D')
    return {
        'symbol': symbol,
        'latestDate': dates[-1],
        'latestValue': values[-1],
        **{name: _changePct(dates, values, days) for name, days in _CHANGE_DAYS},
        'high52w': values[window].max(),
        'low52w': values[window].min(),
        'observations': len(values),
    }


@_tool(f"Risk statistics for one SIP Global index from its log returns between start and end "
       f"(YYYY-MM-DD, both optional). Returns annualVol (annualised standard deviation), var and cvar "
       f"(historical, positive numbers are losses, as a fraction of one observation period's return, at "
       f"the given confidence, default 0.95), maxDrawdown (negative fraction of the peak), sortino "
       f"(annualised, zero threshold), periodsPerYear (inferred from the date spacing) and observations. "
       f"{DATA_NOTE}")
def index_risk(symbol: str, start: str | None = None, end: str | None = None,
               confidence: float = 0.95) -> dict:
    dates, values = _series(symbol, start, end)
    if len(values) < 3:
        raise ValueError("At least 3 observations are needed.")
    returns = np.diff(np.log(values))
    perYear = _periodsPerYear(dates)
    tail = sq.risk.cvar(returns, alpha=1 - confidence)
    return {
        'symbol': symbol,
        'start': dates[0],
        'end': dates[-1],
        'observations': len(values),
        'periodsPerYear': perYear,
        'confidence': confidence,
        'annualVol': returns.std(ddof=1) * math.sqrt(perYear),
        'var': tail['var'],
        'cvar': tail['cvar'],
        'maxDrawdown': sq.risk.maxDrawdown(values)['maxDrawdown'],
        'sortino': sq.risk.sortino(returns, periodsPerYear=perYear)['sortino'],
    }


@_tool("Convert a quantity between mass units. Unit codes: kg, t (metric tonne), lb, st (US short ton), "
       "lt (UK long ton), q (quintal, 100 kg), b60 and b69 (coffee bags), b64 (cocoa bag), b50, b25, "
       "bb (big bag, 1000 kg), d200 (200 kg drum). Returns value in the target unit plus kg, t, lb and "
       "shortTons.")
def convert_mass(qty: float, from_unit: str, to_unit: str) -> dict:
    return sq.physical.units.convertMass(qty, from_unit, to_unit)


@_tool("Restate a price quoted per one unit into other mass units, with no currency conversion. Unit "
       "codes as in convert_mass. Returns perKg, perTonne, perLb, perUnit (per to_unit) and value "
       "(price times qty, in the price currency, when qty in from_unit is given).")
def restate_price(price: float, from_unit: str, to_unit: str, qty: float = 0.0) -> dict:
    return sq.physical.units.restatePrice(price, from_unit, to_unit, qty)


@_tool("Size a load of identical packages for one shipping container. Package length, width and height "
       "are in cm and gross_kg is the weight of one package in kg. container is one of 20gp, 40gp, 40hc "
       "(default), 20rf, 40rh. max_layers 0 means no stacking limit. loss_pct is stowage loss in percent. "
       "Returns packages per layer, layers, units loaded, net kg, cube and payload utilisation in percent "
       "and which limit binds (weight, volume, balanced or incomplete).")
def load_container(length_cm: float, width_cm: float, height_cm: float, gross_kg: float,
                   container: str = '40hc', max_layers: int = 0, loss_pct: float = 0.0) -> dict:
    return sq.physical.containers.loadContainer(length_cm, width_cm, height_cm, gross_kg, container,
                                                max_layers, loss_pct)


@_tool("Landed cost of an import shipment. All money inputs share one currency. price is per unit of qty. "
       "duty_pct and vat_pct are rates in percent. basis is the customs valuation basis, cif (default) or "
       "fob. Duty applies to the customs value, VAT to cif plus duty, destination charges are added after "
       "tax. Returns goods, fob, cif, duty, vat, total, perUnit and upliftPct over goods value. No tariff "
       "schedule is bundled: supply the duty rate.")
def landed_cost(price: float, qty: float, freight: float = 0.0, insurance: float = 0.0,
                origin_charges: float = 0.0, destination_charges: float = 0.0, duty_pct: float = 0.0,
                vat_pct: float = 0.0, basis: str = 'cif') -> dict:
    return sq.physical.landed.landedCost(price, qty, freight, insurance, origin_charges,
                                         destination_charges, duty_pct, vat_pct, basis)


@_tool("Look up one commodity's Harmonized System record by code, slug or name (case insensitive), for "
       "example ABACA. Returns HS codes with descriptions, packing, loading, contract and regulatory notes "
       "and a reference url. National tariff lines and duty rates are not included.")
def hs_lookup(key: str) -> dict:
    return sq.physical.hs.lookup(key)


@_tool("Search Harmonized System records by free text matched against commodity name, code, class and HS "
       "codes or descriptions, for example 5305 or coffee. class_name optionally restricts to one commodity "
       "class. Returns at most limit matches with name, code, slug, className, hs and url.")
def hs_search(query: str = '', class_name: str | None = None, limit: int = 25) -> dict:
    rows = sq.physical.hs.search(query, class_name)
    keys = ('name', 'code', 'slug', 'className', 'hs', 'url')
    return {'count': len(rows), 'records': [{k: r[k] for k in keys} for r in rows[:limit]]}


@_tool("Search the SIP Global spec catalog of graded, located commodity specs. Filters are case insensitive "
       "exact matches: commodity (code or name), country (ISO code or name), class_name, grade (code or "
       "label). Returns the total count and at most limit entries with slug, serial, commodity, grade, "
       "country, region, currency, unit and market. Fetches the catalog from sipglobally.com on first use.")
def find_specs(commodity: str | None = None, country: str | None = None, class_name: str | None = None,
               grade: str | None = None, limit: int = 25) -> dict:
    rows = sq.physical.specs.findSpecs(commodity, country, class_name, grade)
    return {'count': len(rows), 'entries': [{k: e.get(k) for k in _SPEC_FIELDS} for e in rows[:limit]]}


@_tool("What sipQuant knows about an Incoterms 2020 term (EXW, FCA, FAS, FOB, CFR, CIF, CPT, CIP, DAP, DPU, "
       "DDP). Returns the name, whether the named place is in the origin or destination country, whether "
       "it must be a seaport (seaOnly, for FAS, FOB, CFR, CIF) and the kind of named place. Cost and risk "
       "allocation is set by the ICC rules and the contract and is not modelled.")
def incoterm_info(term: str) -> dict:
    info = sq.physical.incoterms.namedPlace(term)
    return {**info, 'seaOnly': sq.physical.incoterms.isSeaTerm(term)}


@_tool("Default cost and risk split by leg for an Incoterms 2020 term (EXW, FCA, FAS, FOB, CFR, CIF, CPT, CIP, "
       "DAP, DPU, DDP). Returns riskAfter (last leg at the seller's risk, null for EXW), riskPoint, the legs "
       "in order with cost and risk, and sellerPays and buyerPays lists. FCA is taken as the seller's export "
       "terminal. The sale contract and the carriage contract govern.")
def incoterm_cost_split(term: str) -> dict:
    return sq.physical.incoterms.costSplit(term)


@_tool("Settlement weight and value after moisture, foreign matter and shrink. gross is in any one weight "
       "unit and price is per that unit. moisture_pct is actual and basis_moisture_pct the contract basis, "
       "both in percent. Foreign matter above foreign_allow_pct is deducted, then shrink_pct. Cargo drier "
       "than the basis earns no extra weight unless credit_dry is true. Returns moistureFactor, the "
       "deductions, settlementWeight, grossValue, settlementValue, priceAdjustment and effectivePrice.")
def settle_weight(gross: float, moisture_pct: float, basis_moisture_pct: float, price: float = 0.0,
                  foreign_pct: float = 0.0, foreign_allow_pct: float = 0.0, shrink_pct: float = 0.0,
                  credit_dry: bool = False) -> dict:
    return sq.physical.quality.settleWeight(gross, moisture_pct, basis_moisture_pct, price, foreign_pct,
                                            foreign_allow_pct, shrink_pct, credit_dry)


@_tool("Laytime, demurrage and despatch. qty is cargo in tonnes, rate_per_day tonnes per day and "
       "elapsed_hours the time from notice of readiness to completion. Turn time and excepted time are "
       "deducted from used time. Rates are per day. despatch_rate defaults to half of demurrage_rate. "
       "Excepted time is assumed inside laytime and despatch is paid on all time saved. Returns allowed "
       "and used hours and days, over and saved hours, demurrage, despatch, net (positive means the "
       "charterer owes the owner) and expiresAfterHours.")
def laytime_demurrage(qty: float, rate_per_day: float, elapsed_hours: float, turn_time_hours: float = 0.0,
                      excepted_hours: float = 0.0, demurrage_rate: float = 0.0,
                      despatch_rate: float | None = None) -> dict:
    return sq.physical.laytime.laytime(qty, rate_per_day, elapsed_hours, turn_time_hours, excepted_hours,
                                       demurrage_rate, despatch_rate)


@_tool("Black-Scholes-Merton European option price with Greeks. S is spot, K strike, T years to expiry, r "
       "the continuously compounded risk-free rate and sigma the annualised volatility, all as decimals "
       "(0.05 is 5 percent). q is the continuous yield or convenience yield. option_type is call or put. "
       "Returns price, delta, gamma, vega, rho and theta.")
def black_scholes(S: float, K: float, T: float, r: float, sigma: float, q: float = 0.0,
                  option_type: str = 'call') -> dict:
    return sq.pricing.options.blackScholes(S, K, T, r, sigma, q, option_type)


@_tool("Implied volatility of a European option from its market price, by Black-Scholes-Merton and "
       "Newton-Raphson. Inputs as in black_scholes. Returns impliedVol as a decimal, or null when the "
       "solver does not converge.")
def implied_vol(price: float, S: float, K: float, T: float, r: float, option_type: str = 'call',
                q: float = 0.0) -> dict:
    return {'impliedVol': sq.pricing.options.impliedVol(price, S, K, T, r, option_type, q)}


@_tool("Fixed for floating commodity swap NPV to the party that pays the fixed price and receives the index. index_curve is the "
       "expected index price at each payment date, schedule_years the payment times in years from today "
       "(same length), notional the quantity per payment, r a flat continuously compounded discount rate "
       "as a decimal. Returns npv, fixedLegPV, floatLegPV and greeks (delta, dv01).")
def commodity_swap(fixed_price: float, index_curve: list[float], notional: float,
                   schedule_years: list[float], r: float) -> dict:
    return sq.trading.otc.commoditySwap(fixed_price, index_curve, notional, schedule_years, r)


_CONFIRM = (" Returns id, type, status, confirm_url, poll_secret, expires_at, summary and amount (paid types). "
            "Nothing is placed yet: show confirm_url to the user and ask them to open it.")


def _intent(intent):
    return {**dataclasses.asdict(intent),
            'next': 'Show confirm_url to the user. Nothing is active until get_intent_status says active.'}


@_tool("List the data plans and tender fees with id, type, name and price. Open, needs no key.")
def list_products() -> list[dict]:
    return sq.desk.products()


def _given(values):
    return {k: v for k, v in values.items() if v is not None}


@_tool("Prepare a market order: a bid or offer, a counter to a posting (ref), or a take of a posting on its "
       "posted terms (mode take, ref and the party fields only). serial is the SIP ID of the market. party, "
       "name, country (ISO 3166 alpha-2) and email of the person who will confirm are required; company is "
       "required when party is company. Enum values: https://sipglobally.com/specs/order-schema.json." + _CONFIRM)
def prepare_order(serial: str, party: str, name: str, country: str, email: str, mode: str | None = None,
                  ref: str | None = None, side: str | None = None, quantity: float | None = None,
                  unit: str | None = None, structure: str | None = None, frequency: str | None = None,
                  firstMonth: str | None = None, price: float | None = None, currency: str | None = None,
                  incoterm: str | None = None, place: str | None = None, payment: str | None = None,
                  inspection: str | None = None, validity: str | None = None, packaging: str | None = None,
                  cropYear: str | None = None, docs: list[str] | None = None, company: str | None = None,
                  phone: str | None = None, siteUrl: str | None = None, role: str | None = None,
                  endUse: str | None = None, notes: str | None = None) -> dict:
    return _intent(sq.desk.prepare_order(**_given(dict(
        serial=serial, party=party, name=name, country=country, email=email, mode=mode, ref=ref, side=side,
        quantity=quantity, unit=unit, structure=structure, frequency=frequency, firstMonth=firstMonth,
        price=price, currency=currency, incoterm=incoterm, place=place, payment=payment, inspection=inspection,
        validity=validity, packaging=packaging, cropYear=cropYear, docs=docs, company=company, phone=phone,
        siteUrl=siteUrl, role=role, endUse=endUse, notes=notes))))


@_tool("Prepare a bid on a Clearance Tender or a quote on a Sourcing Mandate, for the full published quantity. "
       "tender is the tender id, price is per tender unit, validity is close or a YYYY-MM-DD date on or before "
       "the close, country is ISO 3166 alpha-2, and email is the person who will confirm. Bidding is free." + _CONFIRM)
def prepare_bid(tender: str, price: float, validity: str, company: str, name: str, email: str, country: str,
                currency: str | None = None, notes: str | None = None) -> dict:
    return _intent(sq.desk.prepare_bid(**_given(dict(
        tender=tender, price=price, validity=validity, company=company, name=name, email=email,
        country=country, currency=currency, notes=notes))))


@_tool("Prepare a Clearance Tender (side sell) or Sourcing Mandate (side buy). country is the ISO 3166 alpha-2 "
       "code of the location, contactCountry that of the company, deliveryFrom and deliveryTo are YYYY-MM, "
       "reserve is the price per unit in USD. Set offCatalog true with commodity, grade and origin when no "
       "market fits, else give market. The tender fee (USD 450 buy, 350 sell, plus tax) is paid by the user "
       "on the confirm page." + _CONFIRM)
def prepare_tender(side: str, quantity: float, unit: str, location: str, country: str, incoterm: str,
                   deliveryFrom: str, deliveryTo: str, packing: str, cropYear: str, payment: str,
                   inspection: str, reserve: float, company: str, name: str, email: str, contactCountry: str,
                   role: str, market: str | None = None, offCatalog: bool | None = None,
                   commodity: str | None = None, grade: str | None = None, origin: str | None = None,
                   windowDays: int | None = None, documents: list[str] | None = None,
                   phone: str | None = None, website: str | None = None, notes: str | None = None) -> dict:
    return _intent(sq.desk.prepare_tender(**_given(dict(
        side=side, quantity=quantity, unit=unit, location=location, country=country, incoterm=incoterm,
        deliveryFrom=deliveryFrom, deliveryTo=deliveryTo, packing=packing, cropYear=cropYear, payment=payment,
        inspection=inspection, reserve=reserve, company=company, name=name, email=email,
        contactCountry=contactCountry, role=role, market=market, offCatalog=offCatalog, commodity=commodity,
        grade=grade, origin=origin, windowDays=windowDays, documents=documents, phone=phone, website=website,
        notes=notes))))


@_tool("Start a data plan purchase. plan is annual or monthly and email receives the key. The user pays on "
       "the Stripe Checkout page reached from the confirm page." + _CONFIRM)
def start_data_checkout(plan: str, email: str) -> dict:
    return _intent(sq.desk.buy_data(plan, email))


@_tool("State of an intent from prepare_order, prepare_bid, prepare_tender or start_data_checkout. Returns "
       "id, type, status (awaiting_confirmation, awaiting_email, awaiting_payment, active, declined, expired "
       "or cancelled), expires_at and result. Only active means the action happened.")
def get_intent_status(id: str, poll_secret: str) -> dict:
    return sq.desk.status(sq.desk.Intent(id, poll_secret=poll_secret))


@_tool("Collect the API key bought with start_data_checkout once its status is active and key_ready is "
       "true. The key is saved to a file readable by sipQuant and is never returned. Works once per "
       "purchase. A different key already saved is renamed to a .bak file first. Returns saved (the file path), key_id and previous (the backup path or null).")
def collect_data_key(id: str, poll_secret: str) -> dict:
    return sq.desk.collect_key(sq.desk.Intent(id, poll_secret=poll_secret))


def main():
    server.run()


if __name__ == '__main__':
    main()
