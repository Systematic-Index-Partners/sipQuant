"""
Local MCP server exposing SIP Global data and the sipQuant toolkit.

Speaks the Model Context Protocol over stdio so Claude Desktop, Claude Code,
Cursor and other MCP clients can call it. Requires the optional extra
(``pip install "sipQuant[mcp]"``). Data tools use :mod:`sipQuant.data` and
need ``SIP_API_KEY`` (plans: https://sipglobally.com/data/). For a hosted
server with no local install, connect to https://api.sipglobally.com/mcp.

Run with the sipquant-mcp command or python -m sipQuant.mcp.

Tools
-----
list_indices, get_index_history, get_index_summary, index_risk,
convert_mass, restate_price, load_container, landed_cost, hs_lookup,
hs_search, find_specs, incoterm_info, black_scholes, implied_vol,
commodity_swap.

Functions
---------
main : Run the server over stdio.
"""

import functools
import math

import numpy as np
from mcp.server.fastmcp import FastMCP
from mcp.server.fastmcp.exceptions import ToolError

import sipQuant as sq
from sipQuant.data import SIPAPIError

INSTRUCTIONS = (
    "SIP Global publishes transparent price indices for physically settled commodity "
    "markets, and sipQuant is its toolkit for pricing, risk and physical trade logistics. "
    "Use list_indices to discover symbols, then get_index_history, get_index_summary or "
    "index_risk. Data tools require SIP_API_KEY and return every symbol in the plan "
    "(https://sipglobally.com/data/). "
    "Dates are YYYY-MM-DD. The remaining tools are calculators for mass units, container "
    "loads, landed cost, HS codes, the spec catalog, Incoterms, options and swaps."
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
                raise ToolError(f"SIP API error {e.status}: {e.message}{wait}") from None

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


def main():
    server.run()


if __name__ == '__main__':
    main()
