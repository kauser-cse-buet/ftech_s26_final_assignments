import pytest

import app.auth.auth as auth_module
from app.models import Portfolio, User
from app.models.PortfolioAccess import PortfolioAccess


# =============================================================================
# Fixtures
# =============================================================================


@pytest.fixture
def access_setup(db_session, app):
    """Seed users, a portfolio, and access grants for authorization tests."""
    owner = User(username='owner1', firstname='Owner', lastname='One', balance=50000.0)
    viewer = User(username='viewer1', firstname='Viewer', lastname='One', balance=5000.0)
    manager = User(username='manager1', firstname='Manager', lastname='One', balance=5000.0)
    outsider = User(username='outsider1', firstname='Out', lastname='Sider', balance=5000.0)
    extra = User(username='extra1', firstname='Extra', lastname='One', balance=5000.0)

    db_session.add_all([owner, viewer, manager, outsider, extra])
    db_session.flush()

    portfolio = Portfolio(name='Auth Test Portfolio', description='For authorization tests', owner='owner1')
    db_session.add(portfolio)
    db_session.flush()

    db_session.add(PortfolioAccess(portfolio_id=portfolio.id, username='viewer1', role='viewer'))
    db_session.add(PortfolioAccess(portfolio_id=portfolio.id, username='manager1', role='manager'))
    db_session.flush()

    return {
        'portfolio_id': portfolio.id,
        'owner': 'owner1',
        'viewer': 'viewer1',
        'manager': 'manager1',
        'outsider': 'outsider1',
        'extra': 'extra1',
    }


# =============================================================================
# View access (GET /portfolios/<id>)
# =============================================================================


def test_owner_can_view_portfolio(raw_client, make_token, test_jwks, monkeypatch, access_setup):
    monkeypatch.setattr(auth_module, '_get_jwks', lambda: test_jwks)
    token = make_token(username=access_setup['owner'])
    response = raw_client.get(
        f'/portfolios/{access_setup["portfolio_id"]}',
        headers={'Authorization': f'Bearer {token}'},
    )
    assert response.status_code == 200


def test_viewer_can_view_portfolio(raw_client, make_token, test_jwks, monkeypatch, access_setup):
    monkeypatch.setattr(auth_module, '_get_jwks', lambda: test_jwks)
    token = make_token(username=access_setup['viewer'])
    response = raw_client.get(
        f'/portfolios/{access_setup["portfolio_id"]}',
        headers={'Authorization': f'Bearer {token}'},
    )
    assert response.status_code == 200


def test_manager_can_view_portfolio(raw_client, make_token, test_jwks, monkeypatch, access_setup):
    monkeypatch.setattr(auth_module, '_get_jwks', lambda: test_jwks)
    token = make_token(username=access_setup['manager'])
    response = raw_client.get(
        f'/portfolios/{access_setup["portfolio_id"]}',
        headers={'Authorization': f'Bearer {token}'},
    )
    assert response.status_code == 200


def test_outsider_cannot_view_portfolio(raw_client, make_token, test_jwks, monkeypatch, access_setup):
    monkeypatch.setattr(auth_module, '_get_jwks', lambda: test_jwks)
    token = make_token(username=access_setup['outsider'])
    response = raw_client.get(
        f'/portfolios/{access_setup["portfolio_id"]}',
        headers={'Authorization': f'Bearer {token}'},
    )
    assert response.status_code == 403
    assert 'error_msg' in response.get_json()


# =============================================================================
# Trade access (POST /trades/buy and /trades/sell)
# =============================================================================


def test_owner_can_execute_buy(raw_client, make_token, test_jwks, monkeypatch, access_setup, mock_alpha_vantage):
    monkeypatch.setattr(auth_module, '_get_jwks', lambda: test_jwks)
    token = make_token(username=access_setup['owner'])
    response = raw_client.post(
        '/trades/buy',
        json={'portfolio_id': access_setup['portfolio_id'], 'ticker': 'AAPL', 'quantity': 1},
        headers={'Authorization': f'Bearer {token}'},
    )
    assert response.status_code == 201


def test_manager_can_execute_buy(raw_client, make_token, test_jwks, monkeypatch, access_setup, mock_alpha_vantage):
    monkeypatch.setattr(auth_module, '_get_jwks', lambda: test_jwks)
    token = make_token(username=access_setup['manager'])
    response = raw_client.post(
        '/trades/buy',
        json={'portfolio_id': access_setup['portfolio_id'], 'ticker': 'AAPL', 'quantity': 1},
        headers={'Authorization': f'Bearer {token}'},
    )
    assert response.status_code == 201


def test_viewer_cannot_execute_buy(raw_client, make_token, test_jwks, monkeypatch, access_setup):
    monkeypatch.setattr(auth_module, '_get_jwks', lambda: test_jwks)
    token = make_token(username=access_setup['viewer'])
    response = raw_client.post(
        '/trades/buy',
        json={'portfolio_id': access_setup['portfolio_id'], 'ticker': 'AAPL', 'quantity': 1},
        headers={'Authorization': f'Bearer {token}'},
    )
    assert response.status_code == 403


def test_outsider_cannot_execute_buy(raw_client, make_token, test_jwks, monkeypatch, access_setup):
    monkeypatch.setattr(auth_module, '_get_jwks', lambda: test_jwks)
    token = make_token(username=access_setup['outsider'])
    response = raw_client.post(
        '/trades/buy',
        json={'portfolio_id': access_setup['portfolio_id'], 'ticker': 'AAPL', 'quantity': 1},
        headers={'Authorization': f'Bearer {token}'},
    )
    assert response.status_code == 403


# =============================================================================
# Delete access (DELETE /portfolios/<id>)
# =============================================================================


def test_owner_can_delete_portfolio(raw_client, make_token, test_jwks, monkeypatch, access_setup):
    monkeypatch.setattr(auth_module, '_get_jwks', lambda: test_jwks)
    token = make_token(username=access_setup['owner'])
    response = raw_client.delete(
        f'/portfolios/{access_setup["portfolio_id"]}',
        headers={'Authorization': f'Bearer {token}'},
    )
    assert response.status_code == 200


def test_manager_cannot_delete_portfolio(raw_client, make_token, test_jwks, monkeypatch, access_setup):
    monkeypatch.setattr(auth_module, '_get_jwks', lambda: test_jwks)
    token = make_token(username=access_setup['manager'])
    response = raw_client.delete(
        f'/portfolios/{access_setup["portfolio_id"]}',
        headers={'Authorization': f'Bearer {token}'},
    )
    assert response.status_code == 403


def test_viewer_cannot_delete_portfolio(raw_client, make_token, test_jwks, monkeypatch, access_setup):
    monkeypatch.setattr(auth_module, '_get_jwks', lambda: test_jwks)
    token = make_token(username=access_setup['viewer'])
    response = raw_client.delete(
        f'/portfolios/{access_setup["portfolio_id"]}',
        headers={'Authorization': f'Bearer {token}'},
    )
    assert response.status_code == 403


def test_outsider_cannot_delete_portfolio(raw_client, make_token, test_jwks, monkeypatch, access_setup):
    monkeypatch.setattr(auth_module, '_get_jwks', lambda: test_jwks)
    token = make_token(username=access_setup['outsider'])
    response = raw_client.delete(
        f'/portfolios/{access_setup["portfolio_id"]}',
        headers={'Authorization': f'Bearer {token}'},
    )
    assert response.status_code == 403


# =============================================================================
# Create portfolio (POST /portfolios/)
# =============================================================================


def test_user_can_create_own_portfolio(raw_client, make_token, test_jwks, monkeypatch):
    monkeypatch.setattr(auth_module, '_get_jwks', lambda: test_jwks)
    token = make_token(username='admin')
    response = raw_client.post(
        '/portfolios/',
        json={'name': 'My New Portfolio', 'description': 'Self-created', 'username': 'admin'},
        headers={'Authorization': f'Bearer {token}'},
    )
    assert response.status_code == 201


def test_user_cannot_create_portfolio_for_another_user(raw_client, make_token, test_jwks, monkeypatch, access_setup):
    monkeypatch.setattr(auth_module, '_get_jwks', lambda: test_jwks)
    token = make_token(username=access_setup['manager'])
    response = raw_client.post(
        '/portfolios/',
        json={'name': 'Sneaky Portfolio', 'description': 'Creating for owner', 'username': access_setup['owner']},
        headers={'Authorization': f'Bearer {token}'},
    )
    assert response.status_code == 403


# =============================================================================
# Grant access (POST /portfolios/<id>/access)
# =============================================================================


def test_owner_can_grant_access(raw_client, make_token, test_jwks, monkeypatch, access_setup):
    monkeypatch.setattr(auth_module, '_get_jwks', lambda: test_jwks)
    token = make_token(username=access_setup['owner'])
    response = raw_client.post(
        f'/portfolios/{access_setup["portfolio_id"]}/access',
        json={'username': access_setup['extra'], 'role': 'viewer'},
        headers={'Authorization': f'Bearer {token}'},
    )
    assert response.status_code == 201
    data = response.get_json()
    assert 'message' in data


def test_manager_cannot_grant_access(raw_client, make_token, test_jwks, monkeypatch, access_setup):
    monkeypatch.setattr(auth_module, '_get_jwks', lambda: test_jwks)
    token = make_token(username=access_setup['manager'])
    response = raw_client.post(
        f'/portfolios/{access_setup["portfolio_id"]}/access',
        json={'username': access_setup['extra'], 'role': 'viewer'},
        headers={'Authorization': f'Bearer {token}'},
    )
    assert response.status_code == 403


def test_viewer_cannot_grant_access(raw_client, make_token, test_jwks, monkeypatch, access_setup):
    monkeypatch.setattr(auth_module, '_get_jwks', lambda: test_jwks)
    token = make_token(username=access_setup['viewer'])
    response = raw_client.post(
        f'/portfolios/{access_setup["portfolio_id"]}/access',
        json={'username': access_setup['extra'], 'role': 'viewer'},
        headers={'Authorization': f'Bearer {token}'},
    )
    assert response.status_code == 403


def test_grant_access_invalid_role(raw_client, make_token, test_jwks, monkeypatch, access_setup):
    monkeypatch.setattr(auth_module, '_get_jwks', lambda: test_jwks)
    token = make_token(username=access_setup['owner'])
    response = raw_client.post(
        f'/portfolios/{access_setup["portfolio_id"]}/access',
        json={'username': access_setup['extra'], 'role': 'superadmin'},
        headers={'Authorization': f'Bearer {token}'},
    )
    assert response.status_code == 400


def test_owner_can_update_role(raw_client, make_token, test_jwks, monkeypatch, access_setup):
    monkeypatch.setattr(auth_module, '_get_jwks', lambda: test_jwks)
    token = make_token(username=access_setup['owner'])
    # Upgrade viewer to manager
    response = raw_client.post(
        f'/portfolios/{access_setup["portfolio_id"]}/access',
        json={'username': access_setup['viewer'], 'role': 'manager'},
        headers={'Authorization': f'Bearer {token}'},
    )
    assert response.status_code == 201


# =============================================================================
# Revoke access (DELETE /portfolios/<id>/access/<username>)
# =============================================================================


def test_owner_can_revoke_access(raw_client, make_token, test_jwks, monkeypatch, access_setup):
    monkeypatch.setattr(auth_module, '_get_jwks', lambda: test_jwks)
    token = make_token(username=access_setup['owner'])
    response = raw_client.delete(
        f'/portfolios/{access_setup["portfolio_id"]}/access/{access_setup["viewer"]}',
        headers={'Authorization': f'Bearer {token}'},
    )
    assert response.status_code == 200
    data = response.get_json()
    assert 'message' in data


def test_manager_cannot_revoke_access(raw_client, make_token, test_jwks, monkeypatch, access_setup):
    monkeypatch.setattr(auth_module, '_get_jwks', lambda: test_jwks)
    token = make_token(username=access_setup['manager'])
    response = raw_client.delete(
        f'/portfolios/{access_setup["portfolio_id"]}/access/{access_setup["viewer"]}',
        headers={'Authorization': f'Bearer {token}'},
    )
    assert response.status_code == 403


def test_revoke_nonexistent_access_returns_error(raw_client, make_token, test_jwks, monkeypatch, access_setup):
    monkeypatch.setattr(auth_module, '_get_jwks', lambda: test_jwks)
    token = make_token(username=access_setup['owner'])
    response = raw_client.delete(
        f'/portfolios/{access_setup["portfolio_id"]}/access/{access_setup["outsider"]}',
        headers={'Authorization': f'Bearer {token}'},
    )
    assert response.status_code == 500


# =============================================================================
# Transactions view access (GET /portfolios/<id>/transactions)
# =============================================================================


def test_viewer_can_view_transactions(raw_client, make_token, test_jwks, monkeypatch, access_setup):
    monkeypatch.setattr(auth_module, '_get_jwks', lambda: test_jwks)
    token = make_token(username=access_setup['viewer'])
    response = raw_client.get(
        f'/portfolios/{access_setup["portfolio_id"]}/transactions',
        headers={'Authorization': f'Bearer {token}'},
    )
    assert response.status_code == 200


def test_outsider_cannot_view_transactions(raw_client, make_token, test_jwks, monkeypatch, access_setup):
    monkeypatch.setattr(auth_module, '_get_jwks', lambda: test_jwks)
    token = make_token(username=access_setup['outsider'])
    response = raw_client.get(
        f'/portfolios/{access_setup["portfolio_id"]}/transactions',
        headers={'Authorization': f'Bearer {token}'},
    )
    assert response.status_code == 403


# =============================================================================
# Sell access (POST /trades/sell)
# =============================================================================


def test_owner_can_execute_sell(raw_client, make_token, test_jwks, monkeypatch, access_setup, mock_alpha_vantage, db_session):
    from app.models import Investment
    db_session.add(Investment(ticker='AAPL', quantity=5, portfolio_id=access_setup['portfolio_id']))
    db_session.flush()
    monkeypatch.setattr(auth_module, '_get_jwks', lambda: test_jwks)
    token = make_token(username=access_setup['owner'])
    response = raw_client.post(
        '/trades/sell',
        json={'portfolio_id': access_setup['portfolio_id'], 'ticker': 'AAPL', 'quantity': 1},
        headers={'Authorization': f'Bearer {token}'},
    )
    assert response.status_code == 200


def test_manager_can_execute_sell(raw_client, make_token, test_jwks, monkeypatch, access_setup, mock_alpha_vantage, db_session):
    from app.models import Investment
    db_session.add(Investment(ticker='AAPL', quantity=5, portfolio_id=access_setup['portfolio_id']))
    db_session.flush()
    monkeypatch.setattr(auth_module, '_get_jwks', lambda: test_jwks)
    token = make_token(username=access_setup['manager'])
    response = raw_client.post(
        '/trades/sell',
        json={'portfolio_id': access_setup['portfolio_id'], 'ticker': 'AAPL', 'quantity': 1},
        headers={'Authorization': f'Bearer {token}'},
    )
    assert response.status_code == 200


def test_viewer_cannot_execute_sell(raw_client, make_token, test_jwks, monkeypatch, access_setup):
    monkeypatch.setattr(auth_module, '_get_jwks', lambda: test_jwks)
    token = make_token(username=access_setup['viewer'])
    response = raw_client.post(
        '/trades/sell',
        json={'portfolio_id': access_setup['portfolio_id'], 'ticker': 'AAPL', 'quantity': 1},
        headers={'Authorization': f'Bearer {token}'},
    )
    assert response.status_code == 403


# =============================================================================
# Liquidate access (POST /portfolios/<id>/liquidate/)
# =============================================================================


def test_viewer_cannot_liquidate(raw_client, make_token, test_jwks, monkeypatch, access_setup):
    monkeypatch.setattr(auth_module, '_get_jwks', lambda: test_jwks)
    token = make_token(username=access_setup['viewer'])
    response = raw_client.post(
        f'/portfolios/{access_setup["portfolio_id"]}/liquidate/',
        json={'ticker': 'AAPL', 'quantity': 1},
        headers={'Authorization': f'Bearer {token}'},
    )
    assert response.status_code == 403


def test_outsider_cannot_liquidate(raw_client, make_token, test_jwks, monkeypatch, access_setup):
    monkeypatch.setattr(auth_module, '_get_jwks', lambda: test_jwks)
    token = make_token(username=access_setup['outsider'])
    response = raw_client.post(
        f'/portfolios/{access_setup["portfolio_id"]}/liquidate/',
        json={'ticker': 'AAPL', 'quantity': 1},
        headers={'Authorization': f'Bearer {token}'},
    )
    assert response.status_code == 403


# =============================================================================
# Purchase order access (POST /portfolios/purchase)
# =============================================================================


def test_viewer_cannot_purchase(raw_client, make_token, test_jwks, monkeypatch, access_setup):
    monkeypatch.setattr(auth_module, '_get_jwks', lambda: test_jwks)
    token = make_token(username=access_setup['viewer'])
    response = raw_client.post(
        '/portfolios/purchase',
        json={'portfolio_id': access_setup['portfolio_id'], 'ticker': 'AAPL', 'quantity': 1},
        headers={'Authorization': f'Bearer {token}'},
    )
    assert response.status_code == 403


def test_outsider_cannot_purchase(raw_client, make_token, test_jwks, monkeypatch, access_setup):
    monkeypatch.setattr(auth_module, '_get_jwks', lambda: test_jwks)
    token = make_token(username=access_setup['outsider'])
    response = raw_client.post(
        '/portfolios/purchase',
        json={'portfolio_id': access_setup['portfolio_id'], 'ticker': 'AAPL', 'quantity': 1},
        headers={'Authorization': f'Bearer {token}'},
    )
    assert response.status_code == 403


# =============================================================================
# grant_access error path
# =============================================================================


def test_grant_access_nonexistent_target_returns_500(raw_client, make_token, test_jwks, monkeypatch, access_setup):
    monkeypatch.setattr(auth_module, '_get_jwks', lambda: test_jwks)
    token = make_token(username=access_setup['owner'])
    response = raw_client.post(
        f'/portfolios/{access_setup["portfolio_id"]}/access',
        json={'username': 'nobody_at_all', 'role': 'viewer'},
        headers={'Authorization': f'Bearer {token}'},
    )
    assert response.status_code == 500
