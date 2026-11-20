"""
Tests for sipQuant.mcp
"""
import json
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

import numpy as np
import pytest

pytest.importorskip('mcp')

import sipQuant as sq
from sipQuant import mcp as sipmcp


def _series(n=120, step=7):
    dates = np.datetime64('2024-01-01') + np.arange(n) * np.timedelta64(step, 'D')
    values = 100 + 10 * np.sin(np.arange(n) / 9.0) + np.arange(n) * 0.2
    return sq.schema.PriceSeries(dates, values, source='SIP Global', market='TEST')


@pytest.fixture
def fetch(monkeypatch):
    seen = {}

    def fake(symbol, start=None, end=None, key=None):
        seen.update(symbol=symbol, start=start, end=end)
        return _series()

    monkeypatch.setattr(sq.data, 'fetch', fake)
    return seen


def test_tools_registered():
    names = {t.name for t in sipmcp.server._tool_manager.list_tools()}
    assert names == {
        'list_indices', 'get_index_history', 'get_index_summary', 'index_risk',
        'convert_mass', 'restate_price', 'load_container', 'landed_cost', 'hs_lookup',
        'hs_search', 'find_specs', 'incoterm_info', 'black_scholes', 'implied_vol',
        'commodity_swap',
    }


def test_list_indices(monkeypatch):
    rows = [{'symbol': 'CA_VAN_TL', 'name': 'Vancouver', 'currency': 'CAD'}]
    monkeypatch.setattr(sq.data, 'catalog', lambda key=None: rows)
    assert sipmcp.list_indices() == rows


def test_get_index_history(fetch):
    out = sipmcp.get_index_history('TEST', start='2024-01-01', end='2024-06-01')
    json.dumps(out)
    assert fetch == {'symbol': 'TEST', 'start': '2024-01-01', 'end': '2024-06-01'}
    assert out['dates'][:2] == ['2024-01-01', '2024-01-08']
    assert len(out['dates']) == len(out['values']) == 120


def test_get_index_summary(fetch):
    out = sipmcp.get_index_summary('TEST')
    json.dumps(out)
    series = _series()
    assert out['latestDate'] == str(series['dates'][-1])
    assert out['latestValue'] == pytest.approx(series['values'][-1])
    assert out['observations'] == 120
    assert out['change1wPct'] == pytest.approx((series['values'][-1] / series['values'][-2] - 1) * 100)
    assert out['high52w'] >= out['latestValue'] >= out['low52w']


def test_get_index_summary_short_history(monkeypatch):
    dates = np.array(['2024-01-01', '2024-01-08'], dtype='datetime64[D]')
    monkeypatch.setattr(sq.data, 'fetch', lambda *a, **k: sq.schema.PriceSeries(dates, [10.0, 11.0], 'SIP Global', 'T'))
    out = sipmcp.get_index_summary('T')
    assert out['change1wPct'] == pytest.approx(10.0)
    assert out['change1mPct'] is None and out['change1yPct'] is None


def test_index_risk(fetch):
    out = sipmcp.index_risk('TEST', '2024-01-01', '2025-01-01', confidence=0.9)
    json.dumps(out)
    series = _series()
    returns = np.diff(np.log(series['values']))
    assert out['periodsPerYear'] == pytest.approx(365.25 / 7)
    assert out['annualVol'] == pytest.approx(returns.std(ddof=1) * np.sqrt(365.25 / 7))
    assert out['var'] == pytest.approx(sq.risk.var(returns, alpha=0.1)['var'])
    assert out['cvar'] >= out['var']
    assert out['maxDrawdown'] <= 0
    assert out['observations'] == 120


def test_index_risk_too_short(monkeypatch):
    dates = np.array(['2024-01-01', '2024-01-08'], dtype='datetime64[D]')
    monkeypatch.setattr(sq.data, 'fetch', lambda *a, **k: sq.schema.PriceSeries(dates, [10.0, 11.0], 'SIP Global', 'T'))
    with pytest.raises(ValueError):
        sipmcp.index_risk('T')


def test_api_error_becomes_tool_error(monkeypatch):
    def fail(*a, **k):
        raise sq.data.SIPAPIError(429, 'Rate limited. Retry later.', 12)

    monkeypatch.setattr(sq.data, 'fetch', fail)
    with pytest.raises(sipmcp.ToolError, match='429.*Rate limited.*12'):
        sipmcp.get_index_summary('TEST')


def test_convert_mass():
    assert sipmcp.convert_mass(250, 'b60', 't')['value'] == pytest.approx(15.0)


def test_restate_price():
    assert sipmcp.restate_price(1.80, 'lb', 't')['perTonne'] == pytest.approx(3968.32, abs=0.01)


def test_load_container():
    out = sipmcp.load_container(120, 100, 120, 600, '40hc')
    assert out['units'] == 40 and out['limit'] in ('weight', 'volume', 'balanced')


def test_landed_cost():
    assert sipmcp.landed_cost(2400, 20, 1800, 120, 0, 900, 5, 0)['total'] == pytest.approx(53316.0)


def test_hs_tools():
    assert sipmcp.hs_lookup('ABACA')['code'] == 'ABACA'
    found = sipmcp.hs_search('5305', limit=1)
    json.dumps(found)
    assert found['count'] >= 1 and len(found['records']) == 1


def test_find_specs(monkeypatch):
    entries = [{'slug': f's{i}', 'serial': str(i), 'commodity': 'Abaca', 'country': 'Philippines',
                'countryCode': 'PH', 'className': 'Fibre', 'disclaimer': 'x'} for i in range(3)]
    monkeypatch.setattr(sq.physical.specs, 'catalog', lambda url=None: {'entries': entries})
    out = sipmcp.find_specs(commodity='abaca', country='ph', limit=2)
    assert out['count'] == 3 and len(out['entries']) == 2
    assert 'disclaimer' not in out['entries'][0]


def test_incoterm_info():
    assert sipmcp.incoterm_info('cif') == {
        'term': 'CIF', 'name': 'Cost, Insurance and Freight', 'country': 'destination',
        'kind': 'seaport', 'seaOnly': True}
    assert sipmcp.incoterm_info('EXW')['seaOnly'] is False
    with pytest.raises(ValueError):
        sipmcp.incoterm_info('XYZ')


def test_black_scholes_and_implied_vol():
    price = sipmcp.black_scholes(100, 100, 1, 0.05, 0.2)
    json.dumps(price)
    assert sipmcp.implied_vol(price['price'], 100, 100, 1, 0.05)['impliedVol'] == pytest.approx(0.2, abs=1e-4)


def test_implied_vol_not_converged_is_null():
    assert sipmcp.implied_vol(1000.0, 100, 100, 1, 0.05)['impliedVol'] is None


def test_commodity_swap():
    out = sipmcp.commodity_swap(100, [101, 102], 1000, [0.5, 1.0], 0.05)
    json.dumps(out)
    assert out['npv'] == pytest.approx(out['floatLegPV'] - out['fixedLegPV'])


def test_plain_converts_numpy():
    out = sipmcp._plain({'a': np.float64('nan'), 'b': np.arange(2), 'c': np.datetime64('2024-01-01')})
    assert out == {'a': None, 'b': [0, 1], 'c': '2024-01-01'}
