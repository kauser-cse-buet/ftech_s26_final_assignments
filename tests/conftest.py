from __future__ import annotations

import base64
import sys
import time
from pathlib import Path
from typing import Generator

import pytest
from cryptography.hazmat.backends import default_backend
from cryptography.hazmat.primitives.asymmetric import rsa as rsa_module
from cryptography.hazmat.primitives.serialization import Encoding, NoEncryption, PrivateFormat
from flask import Flask
from flask.testing import FlaskClient as _BaseFlaskClient
from flask_sqlalchemy.session import Session
from jose import jwt as jose_jwt
from sqlalchemy.orm import scoped_session

from app import create_app
from app.config import get_config
from app.db import db
from app.models import User
from app.service import alpha_vantage_client
from app.service.alpha_vantage_client import SecurityQuote

project_root = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(project_root))

FlaskClient = _BaseFlaskClient  # keep name available for type hints in test files


class AuthBypassClient(_BaseFlaskClient):
    """Test client that injects a dummy Bearer token on every request so
    that @require_auth passes when validate_token is monkeypatched."""

    def open(self, *args, **kwargs):
        headers = dict(kwargs.pop('headers', {}) or {})
        headers.setdefault('Authorization', 'Bearer test-bypass-token')
        return super().open(*args, headers=headers, **kwargs)


@pytest.fixture(scope='session')
def app() -> Generator[Flask, None, None]:
    test_config = get_config('test')
    test_app = create_app(test_config)
    with test_app.app_context():
        db.create_all()
        _populate_database()
        yield test_app
        db.session.remove()
        db.drop_all()


@pytest.fixture(scope='function')
def client(app, monkeypatch) -> _BaseFlaskClient:
    import app.auth.auth as auth_module
    import app.service.access_service as access_service_module
    monkeypatch.setattr(auth_module, 'validate_token', lambda token: {
        'sub': 'testuser',
        'cognito:username': 'testuser',
    })
    monkeypatch.setattr(access_service_module, 'is_authorized', lambda *args, **kwargs: True)
    original_class = app.test_client_class
    app.test_client_class = AuthBypassClient
    c = app.test_client()
    app.test_client_class = original_class
    return c


@pytest.fixture(scope='function')
def raw_client(app) -> _BaseFlaskClient:
    """Test client with NO auth bypass — use for auth-specific tests."""
    return app.test_client()


@pytest.fixture(scope='session')
def rsa_private_key():
    return rsa_module.generate_private_key(
        public_exponent=65537,
        key_size=2048,
        backend=default_backend(),
    )


@pytest.fixture(scope='session')
def test_jwks(rsa_private_key):
    pub_numbers = rsa_private_key.public_key().public_numbers()

    def _b64url(n: int) -> str:
        length = (n.bit_length() + 7) // 8
        return base64.urlsafe_b64encode(n.to_bytes(length, 'big')).rstrip(b'=').decode()

    return {
        'keys': [{
            'kty': 'RSA',
            'use': 'sig',
            'alg': 'RS256',
            'kid': 'test-key-id',
            'n': _b64url(pub_numbers.n),
            'e': _b64url(pub_numbers.e),
        }]
    }


@pytest.fixture(scope='session')
def make_token(app, rsa_private_key):
    private_pem = rsa_private_key.private_bytes(
        Encoding.PEM, PrivateFormat.TraditionalOpenSSL, NoEncryption()
    ).decode()

    wrong_key = rsa_module.generate_private_key(
        public_exponent=65537, key_size=2048, backend=default_backend()
    )
    wrong_pem = wrong_key.private_bytes(
        Encoding.PEM, PrivateFormat.TraditionalOpenSSL, NoEncryption()
    ).decode()

    region = app.config['COGNITO_REGION']
    user_pool_id = app.config['COGNITO_USER_POOL_ID']
    client_id = app.config['COGNITO_CLIENT_ID']
    issuer = f'https://cognito-idp.{region}.amazonaws.com/{user_pool_id}'

    def _make(username: str = 'testuser', expired: bool = False, wrong_signature: bool = False) -> str:
        now = int(time.time())
        claims = {
            'sub': 'test-sub',
            'cognito:username': username,
            'iss': issuer,
            'aud': client_id,
            'iat': now,
            'exp': now - 3600 if expired else now + 3600,
        }
        key = wrong_pem if wrong_signature else private_pem
        return jose_jwt.encode(claims, key, algorithm='RS256', headers={'kid': 'test-key-id'})

    return _make


@pytest.fixture(scope='function')
def db_session(app, monkeypatch) -> Generator[scoped_session[Session], None, None]:
    with app.app_context():
        connection = db.engine.connect()
        trans = connection.begin()

        test_session = scoped_session(db.session.session_factory)
        test_session.configure(bind=connection)
        test_session.__setattr__('tag', 'test_session')

        def mock_commit():
            test_session.flush()

        monkeypatch.setattr(db, 'session', test_session, raising=True)
        monkeypatch.setattr(test_session, 'commit', mock_commit)
        monkeypatch.setattr(test_session, 'close', lambda: None)

        yield test_session

        test_session.remove()
        trans.rollback()
        connection.close()


@pytest.fixture(scope='function')
def mock_alpha_vantage(monkeypatch):
    def mock_get_quote(ticker: str) -> SecurityQuote | None:
        mock_data = {
            'AAPL': SecurityQuote(ticker='AAPL', issuer='Apple Inc.', price=150.00, date='2026-01-08'),
            'GOOGL': SecurityQuote(ticker='GOOGL', issuer='Alphabet Inc.', price=2800.00, date='2026-01-08'),
            'MSFT': SecurityQuote(ticker='MSFT', issuer='Microsoft Corp.', price=300.00, date='2026-01-08'),
            'TSLA': SecurityQuote(ticker='TSLA', issuer='Tesla Inc.', price=700.00, date='2026-01-08'),
        }
        return mock_data.get(ticker.upper())

    monkeypatch.setattr(alpha_vantage_client, 'get_quote', mock_get_quote)
    return mock_get_quote


@pytest.fixture(scope='function')
def mock_alpha_vantage_response():
    def _create_mock(response_data: dict):
        class MockResponse:
            def raise_for_status(self):
                pass

            def json(self):
                return response_data

        return MockResponse()

    return _create_mock


def _populate_database():
    try:
        admin_user = User(
            username='admin',
            firstname='Admin',
            lastname='User',
            balance=1000.00,
        )
        test_user = User(
            username='testuser',
            firstname='Test',
            lastname='User',
            balance=10000.00,
        )
        db.session.add(admin_user)
        db.session.add(test_user)
    except Exception:
        db.session.rollback()
    finally:
        db.session.commit()
