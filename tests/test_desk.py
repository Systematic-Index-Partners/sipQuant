import json
import os
import stat

import pytest
import sipQuant as sq

from tests.test_data import _Response, _http, _sequence


def _answer(monkeypatch, responses):
    calls = []

    def urlopen(request, timeout=None):
        calls.append(request)
        outcome = responses[min(len(calls), len(responses)) - 1]
        if isinstance(outcome, BaseException):
            raise outcome
        return _Response(json.dumps(outcome).encode() if outcome is not None else b'')

    monkeypatch.setattr(sq.data.urllib.request, 'urlopen', urlopen)
    return calls


def _intent(kind='order', **extra):
    return {'id': 'int_abc', 'type': kind, 'status': 'awaiting_confirmation',
            'confirm_url': 'https://sipglobally.com/confirm/int_abc#c=t', 'poll_secret': 'ps_x',
            'expires_at': '2026-12-16T18:00:00Z', 'summary': {'title': 'T', 'lines': [['Price', 'USD 1']]}, **extra}


@pytest.fixture(autouse=True)
def noKey(monkeypatch):
    monkeypatch.delenv('SIP_API_KEY', raising=False)


def test_products(monkeypatch):
    calls = _answer(monkeypatch, [{'products': [{'id': 'tender_buy'}]}])
    assert sq.desk.products() == [{'id': 'tender_buy'}]
    assert calls[0].full_url.endswith('/v1/products') and calls[0].get_method() == 'GET'
    assert calls[0].get_header('Authorization') is None


def test_prepare_order(monkeypatch):
    calls = _answer(monkeypatch, [_intent()])
    intent = sq.desk.prepare_order(side='sell', email='a@b.co')
    assert isinstance(intent, sq.desk.Intent)
    assert (intent.id, intent.poll_secret, intent.amount) == ('int_abc', 'ps_x', None)
    request = calls[0]
    assert request.get_method() == 'POST' and request.full_url.endswith('/v1/intents')
    assert json.loads(request.data) == {'type': 'order', 'payload': {'side': 'sell', 'email': 'a@b.co'}}


def test_prepare_bid_includes_tender(monkeypatch):
    calls = _answer(monkeypatch, [_intent('bid')])
    sq.desk.prepare_bid('TND-1', price=9400)
    assert json.loads(calls[0].data) == {'type': 'bid', 'payload': {'tender': 'TND-1', 'price': 9400}}


def test_prepare_tender_paid(monkeypatch):
    amount = {'currency': 'USD', 'value': 450, 'tax': 'exclusive'}
    calls = _answer(monkeypatch, [_intent('tender', amount=amount)])
    intent = sq.desk.prepare_tender(side='buy')
    assert intent.amount == amount and json.loads(calls[0].data)['type'] == 'tender'


def test_buy_data(monkeypatch):
    calls = _answer(monkeypatch, [_intent('data_plan')])
    sq.desk.buy_data('annual', 'a@b.co')
    assert json.loads(calls[0].data) == {'type': 'data_plan', 'payload': {'plan': 'annual', 'email': 'a@b.co'}}


def test_prepare_sends_fresh_idempotency_key(monkeypatch):
    calls = _answer(monkeypatch, [_intent()])
    sq.desk.prepare_order(a=1)
    sq.desk.prepare_order(a=1)
    keys = [c.get_header('Idempotency-key') for c in calls]
    assert all(k and len(k) <= 64 and k.replace('-', '').replace('_', '').isalnum() for k in keys)
    assert keys[0] != keys[1]


def test_prepare_retries_with_same_key(monkeypatch, sleeps):
    calls = _sequence(monkeypatch, [_http(503), _intent()])
    sq.desk.prepare_order(a=1)
    assert len(calls) == 2 and calls[0].get_header('Idempotency-key') == calls[1].get_header('Idempotency-key')


def test_prepare_validation_error(monkeypatch):
    _sequence(monkeypatch, [_http(400, body={'error': {'code': 'invalid', 'message': 'Bad.', 'fields': {'email': 'Required'}}})])
    with pytest.raises(sq.data.SIPAPIError) as info:
        sq.desk.prepare_order()
    assert info.value.status == 400 and info.value.fields == {'email': 'Required'}


def test_prepare_uses_key_when_present(monkeypatch):
    monkeypatch.setenv('SIP_API_KEY', 'k')
    calls = _answer(monkeypatch, [_intent()])
    sq.desk.prepare_order()
    assert calls[0].get_header('Authorization') == 'Bearer k'


def test_status_sends_poll_secret(monkeypatch):
    calls = _answer(monkeypatch, [{'id': 'int_abc', 'status': 'active', 'result': {'order_id': 'SIP-ORD-1'}}])
    out = sq.desk.status(sq.desk.Intent('int_abc', poll_secret='ps_x'))
    assert out['result'] == {'order_id': 'SIP-ORD-1'}
    assert calls[0].full_url.endswith('/v1/intents/int_abc') and calls[0].get_header('X-poll-secret') == 'ps_x'


def test_cancel(monkeypatch):
    calls = _answer(monkeypatch, [None])
    assert sq.desk.cancel(sq.desk.Intent('int_abc', poll_secret='ps_x')) is None
    assert calls[0].get_method() == 'DELETE' and calls[0].get_header('X-poll-secret') == 'ps_x'


def test_wait_polls_until_terminal(monkeypatch, sleeps):
    calls = _answer(monkeypatch, [{'status': 'awaiting_confirmation'}, {'status': 'awaiting_email'}, {'status': 'active'}])
    out = sq.desk.wait(sq.desk.Intent('int_abc', poll_secret='ps_x'), interval=2)
    assert out['status'] == 'active' and len(calls) == 3 and sleeps == [2, 2]


def test_wait_returns_last_status_on_timeout(monkeypatch):
    clock = iter(range(0, 1000, 10))
    monkeypatch.setattr('time.monotonic', lambda: next(clock))
    monkeypatch.setattr('time.sleep', lambda s: None)
    _answer(monkeypatch, [{'status': 'awaiting_confirmation'}])
    out = sq.desk.wait(sq.desk.Intent('int_abc', poll_secret='ps_x'), timeout=25, interval=10)
    assert out['status'] == 'awaiting_confirmation'


@pytest.mark.parametrize('status', ['declined', 'expired', 'cancelled'])
def test_wait_stops_on_terminal(monkeypatch, status):
    calls = _answer(monkeypatch, [{'status': status}])
    assert sq.desk.wait(sq.desk.Intent('int_abc', poll_secret='ps_x'))['status'] == status
    assert len(calls) == 1


def test_status_and_cancel_omit_authorization(monkeypatch):
    monkeypatch.setenv('SIP_API_KEY', 'k')
    calls = _answer(monkeypatch, [{'status': 'active'}, None])
    sq.desk.status(sq.desk.Intent('int_abc', poll_secret='ps_x'))
    sq.desk.cancel(sq.desk.Intent('int_abc', poll_secret='ps_x'))
    assert all(c.get_header('Authorization') is None for c in calls)


def test_cancel_not_cancellable(monkeypatch):
    _answer(monkeypatch, [_http(409, body={'error': {'code': 'not_cancellable', 'message': 'Active.'}})])
    with pytest.raises(sq.data.SIPAPIError) as info:
        sq.desk.cancel(sq.desk.Intent('int_abc', poll_secret='ps_x'))
    assert info.value.status == 409 and info.value.code == 'not_cancellable'


def test_collect_key_saves_file_and_hides_key(monkeypatch, configHome):
    monkeypatch.setenv('SIP_API_KEY', 'k')
    calls = _answer(monkeypatch, [{'api_key': 'sip_live_secret', 'key_id': 'kid'}])
    out = sq.desk.collect_key(sq.desk.Intent('int_abc', poll_secret='ps_x'))
    path = configHome / 'sipquant' / 'key'
    assert out == {'saved': str(path), 'key_id': 'kid', 'previous': None}
    assert 'sip_live_secret' not in json.dumps(out)
    assert path.read_text().strip() == 'sip_live_secret'
    assert stat.S_IMODE(os.stat(path).st_mode) == 0o600
    assert len(calls) == 1 and calls[0].get_method() == 'POST' and calls[0].full_url.endswith('/intents/int_abc/key')
    assert calls[0].get_header('X-poll-secret') == 'ps_x' and calls[0].get_header('Authorization') is None


def test_collect_key_backs_up_different_key(monkeypatch, configHome):
    path = configHome / 'sipquant' / 'key'
    path.parent.mkdir(parents=True)
    path.write_text('old')
    os.chmod(path, 0o644)
    _answer(monkeypatch, [{'api_key': 'new', 'key_id': 'kid'}])
    out = sq.desk.collect_key(sq.desk.Intent('int_abc', poll_secret='ps_x'))
    backup = out['previous']
    assert os.path.basename(backup).startswith('key.') and backup.endswith('.bak')
    assert open(backup).read() == 'old' and path.read_text().strip() == 'new'
    assert stat.S_IMODE(os.stat(path).st_mode) == 0o600
    assert 'new' not in json.dumps(out)


def test_collect_key_same_key_keeps_no_backup(monkeypatch, configHome):
    path = configHome / 'sipquant' / 'key'
    path.parent.mkdir(parents=True)
    path.write_text('same\n')
    _answer(monkeypatch, [{'api_key': 'same', 'key_id': 'kid'}])
    assert sq.desk.collect_key(sq.desk.Intent('int_abc', poll_secret='ps_x'))['previous'] is None
    assert os.listdir(path.parent) == ['key']


def test_collected_key_is_used_by_later_calls(monkeypatch):
    _answer(monkeypatch, [{'api_key': 'sip_live_new', 'key_id': 'kid'}])
    sq.desk.collect_key(sq.desk.Intent('int_abc', poll_secret='ps_x'))
    calls = _answer(monkeypatch, [[]])
    sq.data.catalog()
    assert calls[0].get_header('Authorization') == 'Bearer sip_live_new'


def test_collect_key_without_saving(monkeypatch, configHome):
    _answer(monkeypatch, [{'api_key': 'sip_live_secret', 'key_id': 'kid'}])
    out = sq.desk.collect_key(sq.desk.Intent('int_abc', poll_secret='ps_x'), save=False)
    assert out == {'api_key': 'sip_live_secret', 'key_id': 'kid'} and not (configHome / 'sipquant').exists()


@pytest.mark.parametrize('status, code', [(409, 'not_ready'), (410, 'already_collected')])
def test_collect_key_errors(monkeypatch, status, code):
    _answer(monkeypatch, [_http(status, body={'error': {'code': code, 'message': 'No.'}})])
    with pytest.raises(sq.data.SIPAPIError) as info:
        sq.desk.collect_key(sq.desk.Intent('int_abc', poll_secret='ps_x'))
    assert info.value.status == status and info.value.code == code
