import pytest

import app.service.trade_service as trade_service
from app.models import Investment, Portfolio, User


# =============================================================================
# FIXTURES
# =============================================================================


@pytest.fixture(scope='function')
def test_user_with_portfolio(db_session):
    user = User(
        username='traderouteuser',
        firstname='Trade',
        lastname='Route',
        balance=10000.00,
    )
    db_session.add(user)
    db_session.flush()

    portfolio = Portfolio(
        name='Trade Route Portfolio',
        description='Portfolio for trade route tests',
        user=user,
    )
    db_session.add(portfolio)
    db_session.flush()

    portfolio.investments.append(Investment(ticker='AAPL', quantity=20))
    db_session.flush()

    return {'user': user, 'portfolio': portfolio}


# =============================================================================
# POST /trades/buy unit tests
# =============================================================================


def test_buy_success(client, monkeypatch):
    call_count = {'count': 0}

    def mock_buy(**_):
        call_count['count'] += 1

    monkeypatch.setattr(trade_service, 'execute_buy_order', mock_buy)

    response = client.post('/trades/buy', json={'portfolio_id': 1, 'ticker': 'AAPL', 'quantity': 10})
    assert response.status_code == 201
    data = response.get_json()
    assert 'message' in data
    assert call_count['count'] == 1


def test_buy_service_error(client, monkeypatch):
    def mock_buy(**_):
        raise Exception('DB error')

    monkeypatch.setattr(trade_service, 'execute_buy_order', mock_buy)

    response = client.post('/trades/buy', json={'portfolio_id': 1, 'ticker': 'AAPL', 'quantity': 10})
    assert response.status_code == 500
    data = response.get_json()
    assert 'error_msg' in data
    assert 'request_id' in data


def test_buy_insufficient_funds(client, monkeypatch):
    def mock_buy(**_):
        raise trade_service.InsufficientFundsError('Insufficient funds')

    monkeypatch.setattr(trade_service, 'execute_buy_order', mock_buy)

    response = client.post('/trades/buy', json={'portfolio_id': 1, 'ticker': 'AAPL', 'quantity': 10000})
    assert response.status_code == 500
    data = response.get_json()
    assert 'error_msg' in data


def test_buy_missing_portfolio_id(client):
    response = client.post('/trades/buy', json={'ticker': 'AAPL', 'quantity': 10})
    assert response.status_code == 400
    data = response.get_json()
    assert 'error_msg' in data
    assert 'request_id' in data


def test_buy_missing_ticker(client):
    response = client.post('/trades/buy', json={'portfolio_id': 1, 'quantity': 10})
    assert response.status_code == 400
    data = response.get_json()
    assert 'error_msg' in data


def test_buy_missing_quantity(client):
    response = client.post('/trades/buy', json={'portfolio_id': 1, 'ticker': 'AAPL'})
    assert response.status_code == 400
    data = response.get_json()
    assert 'error_msg' in data


def test_buy_zero_portfolio_id(client):
    response = client.post('/trades/buy', json={'portfolio_id': 0, 'ticker': 'AAPL', 'quantity': 10})
    assert response.status_code == 400
    data = response.get_json()
    assert 'error_msg' in data


def test_buy_negative_portfolio_id(client):
    response = client.post('/trades/buy', json={'portfolio_id': -1, 'ticker': 'AAPL', 'quantity': 10})
    assert response.status_code == 400
    data = response.get_json()
    assert 'error_msg' in data


def test_buy_empty_ticker(client):
    response = client.post('/trades/buy', json={'portfolio_id': 1, 'ticker': '', 'quantity': 10})
    assert response.status_code == 400
    data = response.get_json()
    assert 'error_msg' in data


def test_buy_ticker_too_long(client):
    response = client.post('/trades/buy', json={'portfolio_id': 1, 'ticker': 'A' * 11, 'quantity': 10})
    assert response.status_code == 400
    data = response.get_json()
    assert 'error_msg' in data


def test_buy_zero_quantity(client):
    response = client.post('/trades/buy', json={'portfolio_id': 1, 'ticker': 'AAPL', 'quantity': 0})
    assert response.status_code == 400
    data = response.get_json()
    assert 'error_msg' in data


def test_buy_negative_quantity(client):
    response = client.post('/trades/buy', json={'portfolio_id': 1, 'ticker': 'AAPL', 'quantity': -5})
    assert response.status_code == 400
    data = response.get_json()
    assert 'error_msg' in data


def test_buy_invalid_field_types(client):
    response = client.post('/trades/buy', json={'portfolio_id': 'bad', 'ticker': 123, 'quantity': 'ten'})
    assert response.status_code == 400
    data = response.get_json()
    assert 'error_msg' in data


def test_buy_no_body(client):
    response = client.post('/trades/buy', content_type='application/json')
    assert response.status_code == 400
    data = response.get_json()
    assert 'error_msg' in data
    assert 'request_id' in data


# =============================================================================
# POST /trades/sell unit tests
# =============================================================================


def test_sell_success(client, monkeypatch):
    call_count = {'count': 0}

    def mock_sell(**_):
        call_count['count'] += 1

    monkeypatch.setattr(trade_service, 'execute_sell_order', mock_sell)

    response = client.post('/trades/sell', json={'portfolio_id': 1, 'ticker': 'AAPL', 'quantity': 5})
    assert response.status_code == 200
    data = response.get_json()
    assert 'message' in data
    assert call_count['count'] == 1


def test_sell_service_error(client, monkeypatch):
    def mock_sell(**_):
        raise Exception('DB error')

    monkeypatch.setattr(trade_service, 'execute_sell_order', mock_sell)

    response = client.post('/trades/sell', json={'portfolio_id': 1, 'ticker': 'AAPL', 'quantity': 5})
    assert response.status_code == 500
    data = response.get_json()
    assert 'error_msg' in data
    assert 'request_id' in data


def test_sell_missing_portfolio_id(client):
    response = client.post('/trades/sell', json={'ticker': 'AAPL', 'quantity': 5})
    assert response.status_code == 400
    data = response.get_json()
    assert 'error_msg' in data
    assert 'request_id' in data


def test_sell_missing_ticker(client):
    response = client.post('/trades/sell', json={'portfolio_id': 1, 'quantity': 5})
    assert response.status_code == 400
    data = response.get_json()
    assert 'error_msg' in data


def test_sell_missing_quantity(client):
    response = client.post('/trades/sell', json={'portfolio_id': 1, 'ticker': 'AAPL'})
    assert response.status_code == 400
    data = response.get_json()
    assert 'error_msg' in data


def test_sell_zero_quantity(client):
    response = client.post('/trades/sell', json={'portfolio_id': 1, 'ticker': 'AAPL', 'quantity': 0})
    assert response.status_code == 400
    data = response.get_json()
    assert 'error_msg' in data


def test_sell_negative_quantity(client):
    response = client.post('/trades/sell', json={'portfolio_id': 1, 'ticker': 'AAPL', 'quantity': -5})
    assert response.status_code == 400
    data = response.get_json()
    assert 'error_msg' in data


def test_sell_empty_ticker(client):
    response = client.post('/trades/sell', json={'portfolio_id': 1, 'ticker': '', 'quantity': 5})
    assert response.status_code == 400
    data = response.get_json()
    assert 'error_msg' in data


def test_sell_ticker_too_long(client):
    response = client.post('/trades/sell', json={'portfolio_id': 1, 'ticker': 'A' * 11, 'quantity': 5})
    assert response.status_code == 400
    data = response.get_json()
    assert 'error_msg' in data


def test_sell_invalid_field_types(client):
    response = client.post('/trades/sell', json={'portfolio_id': 'bad', 'ticker': 123, 'quantity': 'five'})
    assert response.status_code == 400
    data = response.get_json()
    assert 'error_msg' in data


def test_sell_no_body(client):
    response = client.post('/trades/sell', content_type='application/json')
    assert response.status_code == 400
    data = response.get_json()
    assert 'error_msg' in data
    assert 'request_id' in data


# =============================================================================
# Integration tests
# =============================================================================


def test_buy_integration(client, test_user_with_portfolio, db_session, mock_alpha_vantage):
    portfolio = test_user_with_portfolio['portfolio']
    user = test_user_with_portfolio['user']
    initial_balance = user.balance

    response = client.post('/trades/buy', json={'portfolio_id': portfolio.id, 'ticker': 'MSFT', 'quantity': 2})
    assert response.status_code == 201
    data = response.get_json()
    assert 'message' in data

    db_session.expire_all()
    user_after = db_session.query(User).filter_by(username=user.username).first()
    assert user_after.balance == initial_balance - (300.00 * 2)

    portfolio_after = db_session.query(Portfolio).filter_by(id=portfolio.id).first()
    msft = next((inv for inv in portfolio_after.investments if inv.ticker == 'MSFT'), None)
    assert msft is not None
    assert msft.quantity == 2


def test_sell_integration(client, test_user_with_portfolio, db_session, mock_alpha_vantage):
    portfolio = test_user_with_portfolio['portfolio']
    user = test_user_with_portfolio['user']
    initial_balance = user.balance

    response = client.post('/trades/sell', json={'portfolio_id': portfolio.id, 'ticker': 'AAPL', 'quantity': 5})
    assert response.status_code == 200
    data = response.get_json()
    assert 'message' in data

    db_session.expire_all()
    user_after = db_session.query(User).filter_by(username=user.username).first()
    assert user_after.balance == initial_balance + (150.00 * 5)

    portfolio_after = db_session.query(Portfolio).filter_by(id=portfolio.id).first()
    aapl = next((inv for inv in portfolio_after.investments if inv.ticker == 'AAPL'), None)
    assert aapl is not None
    assert aapl.quantity == 15
