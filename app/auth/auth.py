import functools

import requests
from flask import current_app, g, jsonify, request
from jose import jwt
from jose.exceptions import ExpiredSignatureError, JWTError


class AuthError(Exception):
    pass


def _get_jwks() -> dict:
    from app import cache

    region = current_app.config['COGNITO_REGION']
    user_pool_id = current_app.config['COGNITO_USER_POOL_ID']

    cached = cache.get('cognito_jwks')
    if cached:
        return cached

    url = f'https://cognito-idp.{region}.amazonaws.com/{user_pool_id}/.well-known/jwks.json'
    try:
        resp = requests.get(url, timeout=10)
        resp.raise_for_status()
        jwks = resp.json()
        cache.set('cognito_jwks', jwks, timeout=3600)
        return jwks
    except Exception as e:
        raise AuthError(f'Failed to fetch JWKS: {str(e)}')


def validate_token(token: str) -> dict:
    region = current_app.config['COGNITO_REGION']
    user_pool_id = current_app.config['COGNITO_USER_POOL_ID']
    client_id = current_app.config['COGNITO_CLIENT_ID']
    issuer = f'https://cognito-idp.{region}.amazonaws.com/{user_pool_id}'

    try:
        jwks = _get_jwks()

        headers = jwt.get_unverified_headers(token)
        kid = headers.get('kid')

        keys = jwks.get('keys', [])
        key = next((k for k in keys if k.get('kid') == kid), None) or (keys[0] if keys else None)
        if not key:
            raise AuthError('No valid key found in JWKS')

        claims = jwt.decode(token, key, algorithms=['RS256'], audience=client_id, issuer=issuer,
                            options={'verify_at_hash': False})
        return claims
    except ExpiredSignatureError:
        raise AuthError('Token has expired')
    except JWTError as e:
        raise AuthError(f'Invalid token: {str(e)}')
    except AuthError:
        raise
    except Exception as e:
        raise AuthError(f'Token validation failed: {str(e)}')


def require_auth(f):
    @functools.wraps(f)
    def decorated(*args, **kwargs):
        auth_header = request.headers.get('Authorization', '')
        if not auth_header.startswith('Bearer '):
            current_app.logger.warning('Missing or invalid Authorization header')
            return jsonify({
                'error_msg': 'Missing or invalid Authorization header',
                'request_id': g.get('request_id', 'N/A'),
            }), 403

        token = auth_header[len('Bearer '):]
        try:
            claims = validate_token(token)
            g.current_user = claims.get('cognito:username') or claims.get('sub')
            current_app.logger.debug(f'Authenticated user: {g.current_user}')
        except AuthError as e:
            current_app.logger.warning(f'Authentication failed: {str(e)}')
            return jsonify({
                'error_msg': str(e),
                'request_id': g.get('request_id', 'N/A'),
            }), 403

        return f(*args, **kwargs)

    return decorated
