import io
import json
import urllib.error

import numpy as np
import pytest
import sipQuant as sq


class _Response(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.close()


def _capture(monkeypatch, body):
    seen = {}

    def urlopen(request, timeout=None):
        seen['request'] = request
        return _Response(json.dumps(body).encode())

    monkeypatch.setattr(sq.data.urllib.request, 'urlopen', urlopen)
    return seen


def _fail(monkeypatch, status, body, headers=None):
    def urlopen(request, timeout=None):
        raise urllib.error.HTTPError(request.full_url, status, 'reason', headers or {},
                                     io.BytesIO(json.dumps(body).encode()))

    monkeypatch.setattr(sq.data.urllib.request, 'urlopen', urlopen)


@pytest.fixture(autouse=True)
def _key(monkeypatch):
    monkeypatch.setenv('SIP_API_KEY', 'test')


def test_missing_key_raises_401_without_request(monkeypatch):
    monkeypatch.delenv('SIP_API_KEY')
    seen = _capture(monkeypatch, [])
    with pytest.raises(sq.data.SIPAPIError) as info:
        sq.data.catalog()
    assert info.value.status == 401 and 'request' not in seen


def test_key_sends_bearer(monkeypatch):
    seen = _capture(monkeypatch, [])
    sq.data.catalog(key='abc')
    assert seen['request'].get_header('Authorization') == 'Bearer abc'


def test_env_key_and_base_url(monkeypatch):
    monkeypatch.setenv('SIP_API_KEY', 'env')
    monkeypatch.setenv('SIP_API_URL', 'http://localhost:9/v1/')
    seen = _capture(monkeypatch, [])
    sq.data.catalog()
    assert seen['request'].full_url == 'http://localhost:9/v1/indices'
    assert seen['request'].get_header('Authorization') == 'Bearer env'


def test_fetch_builds_price_series(monkeypatch):
    seen = _capture(monkeypatch, {'symbol': 'A B', 'currency': 'CAD', 'unit': 'MT', 'frequency': 'daily',
                                  'values': [['2026-01-01', 10.0], ['2026-01-02', 11.5]]})
    ps = sq.data.fetch('A B', start='2026-01-01')
    assert '/indices/A%20B?' in seen['request'].full_url
    assert 'start=2026-01-01' in seen['request'].full_url and 'end=' not in seen['request'].full_url
    assert ps['dates'][0] == np.datetime64('2026-01-01')
    np.testing.assert_allclose(ps['values'], [10.0, 11.5])


@pytest.mark.parametrize('status', [400, 401, 403, 404])
def test_error_body_message(monkeypatch, status):
    _fail(monkeypatch, status, {'error': f'message {status}'})
    with pytest.raises(sq.data.SIPAPIError) as info:
        sq.data.fetch('X')
    assert info.value.status == status
    assert info.value.message == f'message {status}'
    assert info.value.retry_after is None


def test_rate_limit_retry_after(monkeypatch, sleeps):
    _fail(monkeypatch, 429, {'error': 'slow down'}, {'Retry-After': '17'})
    with pytest.raises(sq.data.SIPAPIError) as info:
        sq.data.catalog()
    assert info.value.status == 429
    assert info.value.retry_after == 17
    assert 'slow down' in str(info.value)


def test_error_without_json_body(monkeypatch):
    def urlopen(request, timeout=None):
        raise urllib.error.HTTPError(request.full_url, 403, 'Forbidden', {}, io.BytesIO(b'<html>'))

    monkeypatch.setattr(sq.data.urllib.request, 'urlopen', urlopen)
    with pytest.raises(sq.data.SIPAPIError) as info:
        sq.data.catalog()
    assert info.value.message == 'Symbol not included in your plan.'


def _sequence(monkeypatch, outcomes):
    calls = []

    def urlopen(request, timeout=None):
        calls.append(request)
        outcome = outcomes[min(len(calls), len(outcomes)) - 1]
        if isinstance(outcome, BaseException):
            raise outcome
        return _Response(json.dumps(outcome).encode())

    monkeypatch.setattr(sq.data.urllib.request, 'urlopen', urlopen)
    return calls


def _http(status, headers=None, body=None):
    return urllib.error.HTTPError('http://x', status, 'reason', headers or {},
                                  io.BytesIO(json.dumps(body or {'error': 'x'}).encode()))


def test_key_resolution_order(monkeypatch, configHome):
    path = configHome / 'sipquant' / 'key'
    path.parent.mkdir(parents=True)
    path.write_text('file\n')
    seen = _capture(monkeypatch, [])
    monkeypatch.delenv('SIP_API_KEY')
    sq.data.catalog()
    assert seen['request'].get_header('Authorization') == 'Bearer file'
    monkeypatch.setenv('SIP_API_KEY', 'env')
    sq.data.catalog()
    assert seen['request'].get_header('Authorization') == 'Bearer env'
    sq.data.catalog(key='arg')
    assert seen['request'].get_header('Authorization') == 'Bearer arg'


def test_key_file_default_home(monkeypatch, tmp_path):
    monkeypatch.delenv('XDG_CONFIG_HOME')
    monkeypatch.setenv('HOME', str(tmp_path))
    assert sq.data._keyFile() == str(tmp_path / '.config' / 'sipquant' / 'key')


def test_request_optional_key_sends_no_auth(monkeypatch):
    monkeypatch.delenv('SIP_API_KEY')
    seen = _capture(monkeypatch, {'ok': True})
    assert sq.data._request('GET', '/products', require_key=False) == {'ok': True}
    assert seen['request'].get_header('Authorization') is None


def test_request_post_body_and_empty_response(monkeypatch):
    seen = {}

    def urlopen(request, timeout=None):
        seen['request'] = request
        return _Response(b'')

    monkeypatch.setattr(sq.data.urllib.request, 'urlopen', urlopen)
    assert sq.data._request('DELETE', '/intents/a', {'a': 1}, {'X-Poll-Secret': 's'}) is None
    request = seen['request']
    assert request.get_method() == 'DELETE' and json.loads(request.data) == {'a': 1}
    assert request.get_header('Content-type') == 'application/json'
    assert request.get_header('X-poll-secret') == 's'


def test_retry_429_honours_retry_after_capped(monkeypatch, sleeps):
    calls = _sequence(monkeypatch, [_http(429, {'Retry-After': '99'}), _http(429, {'Retry-After': '3'}), {'ok': 1}])
    assert sq.data._request('POST', '/intents', {}) == {'ok': 1}
    assert len(calls) == 3 and sleeps == [30, 3]


def test_retry_gives_up_after_two_retries(monkeypatch, sleeps):
    calls = _sequence(monkeypatch, [_http(429, {'Retry-After': '17'})])
    with pytest.raises(sq.data.SIPAPIError) as info:
        sq.data.catalog()
    assert len(calls) == 3 and sleeps == [17, 17] and info.value.retry_after == 17


def test_retry_5xx_for_get(monkeypatch, sleeps):
    calls = _sequence(monkeypatch, [_http(503), _http(502), []])
    assert sq.data.catalog() == []
    assert len(calls) == 3 and sleeps == [1, 2]


def test_no_retry_5xx_for_post_without_idempotency(monkeypatch, sleeps):
    calls = _sequence(monkeypatch, [_http(503), {'ok': 1}])
    with pytest.raises(sq.data.SIPAPIError) as info:
        sq.data._request('POST', '/intents', {})
    assert info.value.status == 503 and len(calls) == 1 and sleeps == []


def test_retry_5xx_for_post_with_idempotency(monkeypatch, sleeps):
    calls = _sequence(monkeypatch, [_http(504), {'ok': 1}])
    assert sq.data._request('POST', '/intents', {}, {'Idempotency-Key': 'k'}) == {'ok': 1}
    assert len(calls) == 2 and calls[0].get_header('Idempotency-key') == 'k'


def test_no_retry_on_client_error(monkeypatch, sleeps):
    calls = _sequence(monkeypatch, [_http(400), {'ok': 1}])
    with pytest.raises(sq.data.SIPAPIError):
        sq.data.catalog()
    assert len(calls) == 1


@pytest.mark.parametrize('error', [urllib.error.URLError('refused'), TimeoutError('timed out')])
def test_network_errors_raise_status_zero(monkeypatch, sleeps, error):
    _sequence(monkeypatch, [error])
    with pytest.raises(sq.data.SIPAPIError) as info:
        sq.data.catalog()
    assert info.value.status == 0 and sleeps == []


def test_structured_error_body(monkeypatch):
    _fail(monkeypatch, 400, {'error': {'code': 'invalid', 'message': 'Bad.', 'fields': {'email': 'Required'}}})
    with pytest.raises(sq.data.SIPAPIError) as info:
        sq.data._request('POST', '/intents', {})
    assert (info.value.message, info.value.code, info.value.fields) == ('Bad.', 'invalid', {'email': 'Required'})
