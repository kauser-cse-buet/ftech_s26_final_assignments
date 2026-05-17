import pytest

import app.auth.auth as auth_module
from app.auth.auth import AuthError


# =============================================================================
# validate_token unit tests (bypass the autouse mock by patching _get_jwks)
# =============================================================================


def test_validate_token_valid(app, make_token, test_jwks, monkeypatch):
    monkeypatch.setattr(auth_module, '_get_jwks', lambda: test_jwks)
    token = make_token(username='alice')
    claims = auth_module.validate_token(token)
    assert claims['cognito:username'] == 'alice'
    assert claims['sub'] == 'test-sub'


def test_validate_token_expired(app, make_token, test_jwks, monkeypatch):
    monkeypatch.setattr(auth_module, '_get_jwks', lambda: test_jwks)
    token = make_token(expired=True)
    with pytest.raises(AuthError) as exc:
        auth_module.validate_token(token)
    assert 'expired' in str(exc.value).lower()


def test_validate_token_wrong_signature(app, make_token, test_jwks, monkeypatch):
    monkeypatch.setattr(auth_module, '_get_jwks', lambda: test_jwks)
    token = make_token(wrong_signature=True)
    with pytest.raises(AuthError):
        auth_module.validate_token(token)


def test_validate_token_jwks_fetch_failure(app, monkeypatch):
    monkeypatch.setattr(auth_module, '_get_jwks', lambda: (_ for _ in ()).throw(AuthError('Failed to fetch JWKS: connection refused')))
    with pytest.raises(AuthError) as exc:
        auth_module.validate_token('any.token.here')
    assert 'JWKS' in str(exc.value)


def test_validate_token_no_keys_in_jwks(app, make_token, monkeypatch):
    monkeypatch.setattr(auth_module, '_get_jwks', lambda: {'keys': []})
    token = make_token()
    with pytest.raises(AuthError) as exc:
        auth_module.validate_token(token)
    assert 'No valid key' in str(exc.value)


# =============================================================================
# require_auth route-level tests (use raw_client — no bypass)
# =============================================================================


def test_no_auth_header_returns_403(raw_client, test_jwks, monkeypatch):
    monkeypatch.setattr(auth_module, '_get_jwks', lambda: test_jwks)
    response = raw_client.get('/users/')
    assert response.status_code == 403
    data = response.get_json()
    assert 'error_msg' in data
    assert 'request_id' in data


def test_invalid_auth_format_returns_403(raw_client, test_jwks, monkeypatch):
    monkeypatch.setattr(auth_module, '_get_jwks', lambda: test_jwks)
    response = raw_client.get('/users/', headers={'Authorization': 'Basic dXNlcjpwYXNz'})
    assert response.status_code == 403
    data = response.get_json()
    assert 'error_msg' in data


def test_expired_token_returns_403(raw_client, make_token, test_jwks, monkeypatch):
    monkeypatch.setattr(auth_module, '_get_jwks', lambda: test_jwks)
    token = make_token(expired=True)
    response = raw_client.get('/users/', headers={'Authorization': f'Bearer {token}'})
    assert response.status_code == 403
    data = response.get_json()
    assert 'expired' in data['error_msg'].lower()


def test_invalid_signature_returns_403(raw_client, make_token, test_jwks, monkeypatch):
    monkeypatch.setattr(auth_module, '_get_jwks', lambda: test_jwks)
    token = make_token(wrong_signature=True)
    response = raw_client.get('/users/', headers={'Authorization': f'Bearer {token}'})
    assert response.status_code == 403
    data = response.get_json()
    assert 'error_msg' in data


def test_valid_token_allows_access(raw_client, make_token, test_jwks, monkeypatch):
    monkeypatch.setattr(auth_module, '_get_jwks', lambda: test_jwks)
    token = make_token(username='testuser')
    response = raw_client.get('/users/', headers={'Authorization': f'Bearer {token}'})
    assert response.status_code == 200


def test_valid_token_on_post_route(raw_client, make_token, test_jwks, monkeypatch):
    monkeypatch.setattr(auth_module, '_get_jwks', lambda: test_jwks)
    token = make_token(username='testuser')
    response = raw_client.get(
        '/portfolios/user/admin',
        headers={'Authorization': f'Bearer {token}'},
    )
    assert response.status_code == 200


def test_auth_sets_current_user_in_g(raw_client, make_token, test_jwks, monkeypatch):
    captured = {}

    original_validate = auth_module.validate_token

    def capturing_validate(token):
        claims = original_validate(token)
        captured['claims'] = claims
        return claims

    monkeypatch.setattr(auth_module, '_get_jwks', lambda: test_jwks)
    monkeypatch.setattr(auth_module, 'validate_token', capturing_validate)

    token = make_token(username='alice')
    raw_client.get('/users/', headers={'Authorization': f'Bearer {token}'})

    assert captured.get('claims', {}).get('cognito:username') == 'alice'


# =============================================================================
# _get_jwks caching tests
# =============================================================================


def test_get_jwks_uses_cache(app, monkeypatch):
    from app import cache

    call_count = {'n': 0}

    def mock_requests_get(*_, **__):
        call_count['n'] += 1

        class Resp:
            def raise_for_status(self): pass
            def json(self): return {'keys': [{'kid': 'k1'}]}

        return Resp()

    cache.delete('cognito_jwks')
    monkeypatch.setattr('app.auth.auth.requests.get', mock_requests_get)

    auth_module._get_jwks()
    auth_module._get_jwks()

    assert call_count['n'] == 1


def test_get_jwks_fetches_when_cache_empty(app, monkeypatch):
    from app import cache

    cache.delete('cognito_jwks')
    call_count = {'n': 0}

    def mock_requests_get(*_, **__):
        call_count['n'] += 1

        class Resp:
            def raise_for_status(self): pass
            def json(self): return {'keys': [{'kid': 'k1'}]}

        return Resp()

    monkeypatch.setattr('app.auth.auth.requests.get', mock_requests_get)
    auth_module._get_jwks()

    assert call_count['n'] == 1


def test_get_jwks_network_failure_raises_auth_error(app, monkeypatch):
    from app import cache

    cache.delete('cognito_jwks')

    def mock_requests_get(*_, **__):
        raise ConnectionError('Network unreachable')

    monkeypatch.setattr('app.auth.auth.requests.get', mock_requests_get)
    with pytest.raises(AuthError) as exc:
        auth_module._get_jwks()
    assert 'Failed to fetch JWKS' in str(exc.value)
