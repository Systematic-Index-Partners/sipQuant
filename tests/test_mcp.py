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
from mcp.server.fastmcp.exceptions import ToolError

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
        'hs_search', 'find_specs', 'incoterm_info', 'incoterm_cost_split', 'settle_weight',
        'laytime_demurrage', 'black_scholes', 'implied_vol', 'commodity_swap',
        'list_products', 'prepare_order', 'prepare_bid', 'prepare_tender', 'start_data_checkout',
        'get_intent_status', 'collect_data_key',
    }


def _intent(kind='order'):
    return sq.desk.Intent('int_abc', kind, 'awaiting_confirmation', 'https://sipglobally.com/confirm/int_abc#c=t',
                          'ps_x', '2026-12-16T18:00:00Z', {'title': 'T', 'lines': []}, None)


def test_instructions_require_showing_confirm_url():
    assert 'confirm_url' in sipmcp.INSTRUCTIONS and 'read-only' not in sipmcp.INSTRUCTIONS
    assert 'until get_intent_status reports active' in sipmcp.INSTRUCTIONS


def test_list_products(monkeypatch):
    monkeypatch.setattr(sq.desk, 'products', lambda: [{'id': 'tender_buy'}])
    assert sipmcp.list_products() == [{'id': 'tender_buy'}]


def test_prepare_order_tool(monkeypatch):
    seen = {}
    monkeypatch.setattr(sq.desk, 'prepare_order', lambda **f: seen.update(f) or _intent())
    out = sipmcp.prepare_order('SIP-1', 'person', 'A', 'CA', 'a@b.co', side='sell')
    json.dumps(out)
    assert seen == {'serial': 'SIP-1', 'party': 'person', 'name': 'A', 'country': 'CA', 'email': 'a@b.co', 'side': 'sell'}
    assert out['confirm_url'].startswith('https://sipglobally.com/confirm/') and out['poll_secret'] == 'ps_x'
    assert 'confirm_url' in out['next']


def test_prepare_bid_tool(monkeypatch):
    seen = {}
    monkeypatch.setattr(sq.desk, 'prepare_bid', lambda tender, **f: seen.update(tender=tender, **f) or _intent('bid'))
    sipmcp.prepare_bid('TND-1', 9400, 'close', 'Co', 'A', 'a@b.co', 'CA')
    assert seen == {'tender': 'TND-1', 'price': 9400, 'validity': 'close', 'company': 'Co', 'name': 'A',
                    'email': 'a@b.co', 'country': 'CA'}


def test_prepare_tender_tool(monkeypatch):
    seen = {}
    monkeypatch.setattr(sq.desk, 'prepare_tender', lambda **f: seen.update(f) or _intent('tender'))
    out = sipmcp.prepare_tender('buy', 100, 't', 'Rotterdam', 'NL', 'CIF', '2027-01', '2027-03', 'bulk', '2026',
                                'LC', 'SGS', 500, 'Co', 'A', 'a@b.co', 'CA', 'trader', windowDays=60)
    assert out['type'] == 'tender' and seen['windowDays'] == 60 and 'notes' not in seen


def test_start_data_checkout_tool(monkeypatch):
    monkeypatch.setattr(sq.desk, 'buy_data', lambda plan, email: _intent('data_plan'))
    assert sipmcp.start_data_checkout('annual', 'a@b.co')['type'] == 'data_plan'


def test_get_intent_status_tool(monkeypatch):
    seen = {}
    monkeypatch.setattr(sq.desk, 'status', lambda intent: seen.update(id=intent.id, secret=intent.poll_secret) or {'status': 'active'})
    assert sipmcp.get_intent_status('int_abc', 'ps_x') == {'status': 'active'}
    assert seen == {'id': 'int_abc', 'secret': 'ps_x'}


def test_collect_data_key_tool_never_returns_key(monkeypatch):
    monkeypatch.setattr(sq.desk, 'collect_key', lambda intent: {'saved': '/k', 'key_id': 'kid', 'previous': None})
    assert sipmcp.collect_data_key('int_abc', 'ps_x') == {'saved': '/k', 'key_id': 'kid', 'previous': None}


def test_intent_error_becomes_tool_error(monkeypatch):
    def fail(**fields):
        raise sq.data.SIPAPIError(400, 'Bad.', fields={'email': 'Required'})

    monkeypatch.setattr(sq.desk, 'prepare_order', fail)
    with pytest.raises(ToolError, match="400: Bad. .*email"):
        sipmcp.prepare_order({})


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


def test_settle_weight():
    out = sipmcp.settle_weight(100, 16, 14, 300, 2.5, 2, 0.5)
    assert out['settlementWeight'] == pytest.approx(100 * (0.84 / 0.86) * 0.995 * 0.995)


def test_incoterm_cost_split():
    out = sipmcp.incoterm_cost_split('fob')
    assert out['riskAfter'] == 'originTerminal' and 'mainCarriage' in out['buyerPays']


def test_laytime_demurrage():
    out = sipmcp.laytime_demurrage(50000, 10000, 156, 12, 24, 18000, 9000)
    assert out['allowedHours'] == 120 and out['net'] == 0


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
