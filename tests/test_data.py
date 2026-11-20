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


def test_rate_limit_retry_after(monkeypatch):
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
