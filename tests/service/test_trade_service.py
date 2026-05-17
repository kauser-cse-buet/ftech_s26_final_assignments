import pytest

import app.service.alpha_vantage_client as alpha_vantage_client
import app.service.trade_service as trade_service
import app.service.transaction_service as transaction_service
from app.db import db
from app.models import Investment, Portfolio, User


@pytest.fixture(autouse=True)
def setup(db_session):
    user = User(
        username='tradeuser',
        firstname='Trade',
        lastname='User',
        balance=10000.0,
    )
    db_session.add(user)
    db_session.flush()

    portfolio1 = Portfolio(name='Trade Portfolio 1', description='Has AAPL holdings', user=user)
    portfolio2 = Portfolio(name='Trade Portfolio 2', description='Empty portfolio', user=user)
    db_session.add_all([portfolio1, portfolio2])
    db_session.flush()

    portfolio1.investments.append(Investment(ticker='AAPL', quantity=10))
    db_session.flush()

    return {'user': user, 'portfolio1': portfolio1, 'portfolio2': portfolio2}


# =============================================================================
# execute_buy_order tests
# =============================================================================


def test_buy_order_success(setup, db_session, mock_alpha_vantage):
    portfolio = setup['portfolio2']
    user = setup['user']
    initial_balance = user.balance

    trade_service.execute_buy_order(portfolio.id, 'AAPL', 5)

    db_session.expire_all()
    user_after = db_session.query(User).filter_by(username='tradeuser').one()
    assert user_after.balance == initial_balance - (150.00 * 5)

    portfolio_after = db_session.query(Portfolio).filter_by(id=portfolio.id).one()
    assert len(portfolio_after.investments) == 1
    assert portfolio_after.investments[0].ticker == 'AAPL'
    assert portfolio_after.investments[0].quantity == 5

    transactions = transaction_service.get_transactions_by_portfolio_id(portfolio.id)
    assert len(transactions) == 1
    assert transactions[0].ticker == 'AAPL'
    assert transactions[0].quantity == 5
    assert transactions[0].price == 150.00
    assert transactions[0].transaction_type == 'BUY'


def test_buy_order_adds_to_existing_investment(setup, db_session, mock_alpha_vantage):
    portfolio = setup['portfolio1']

    trade_service.execute_buy_order(portfolio.id, 'AAPL', 5)

    db_session.expire_all()
    portfolio_after = db_session.query(Portfolio).filter_by(id=portfolio.id).one()
    aapl = next(inv for inv in portfolio_after.investments if inv.ticker == 'AAPL')
    assert aapl.quantity == 15


def test_buy_order_multiple_same_ticker(setup, db_session, mock_alpha_vantage):
    portfolio = setup['portfolio2']

    trade_service.execute_buy_order(portfolio.id, 'AAPL', 5)
    trade_service.execute_buy_order(portfolio.id, 'AAPL', 3)

    db_session.expire_all()
    portfolio_after = db_session.query(Portfolio).filter_by(id=portfolio.id).one()
    assert len(portfolio_after.investments) == 1
    assert portfolio_after.investments[0].quantity == 8


def test_buy_order_insufficient_funds(setup, db_session, mock_alpha_vantage):
    portfolio = setup['portfolio2']

    with pytest.raises(trade_service.TradeError) as exc:
        trade_service.execute_buy_order(portfolio.id, 'AAPL', 10000)
    assert 'Insufficient funds' in str(exc.value)


def test_buy_order_invalid_portfolio(db_session, mock_alpha_vantage):
    with pytest.raises(trade_service.TradeError) as exc:
        trade_service.execute_buy_order(9999, 'AAPL', 5)
    assert 'does not exist' in str(exc.value)


def test_buy_order_invalid_ticker(setup, db_session, mock_alpha_vantage):
    portfolio = setup['portfolio2']

    with pytest.raises(trade_service.TradeError) as exc:
        trade_service.execute_buy_order(portfolio.id, 'NONEXISTENT', 5)
    assert 'does not exist or market data unavailable' in str(exc.value)


def test_buy_order_invalid_parameters(setup, db_session, mock_alpha_vantage):
    portfolio = setup['portfolio2']

    with pytest.raises(trade_service.TradeError):
        trade_service.execute_buy_order(None, 'AAPL', 5)  # type: ignore

    with pytest.raises(trade_service.TradeError):
        trade_service.execute_buy_order(portfolio.id, '', 5)

    with pytest.raises(trade_service.TradeError):
        trade_service.execute_buy_order(portfolio.id, 'AAPL', 0)

    with pytest.raises(trade_service.TradeError):
        trade_service.execute_buy_order(portfolio.id, 'AAPL', -5)


def test_buy_order_portfolio_without_user(setup, db_session, mock_alpha_vantage, monkeypatch):
    portfolio = setup['portfolio2']

    def mock_query(_):
        class MockQuery:
            def filter_by(self, **kwargs):
                return self

            def one_or_none(self):
                orphan = Portfolio(name='Orphan', description='No user')
                orphan.id = portfolio.id
                orphan.user = None  # type: ignore
                orphan.investments = []
                return orphan

        return MockQuery()

    monkeypatch.setattr(db.session, 'query', mock_query)

    with pytest.raises(trade_service.TradeError) as exc:
        trade_service.execute_buy_order(portfolio.id, 'AAPL', 5)
    assert 'does not exist' in str(exc.value)


def test_buy_order_quote_unavailable(setup, db_session, monkeypatch):
    portfolio = setup['portfolio2']
    monkeypatch.setattr(alpha_vantage_client, 'get_quote', lambda _: None)

    with pytest.raises(trade_service.TradeError) as exc:
        trade_service.execute_buy_order(portfolio.id, 'AAPL', 5)
    assert 'does not exist or market data unavailable' in str(exc.value)


# =============================================================================
# execute_sell_order tests
# =============================================================================


def test_sell_order_partial(setup, db_session, mock_alpha_vantage):
    portfolio = setup['portfolio1']
    user = setup['user']
    initial_balance = user.balance

    trade_service.execute_sell_order(portfolio.id, 'AAPL', 5)

    db_session.expire_all()
    user_after = db_session.query(User).filter_by(username='tradeuser').one()
    assert user_after.balance == initial_balance + (150.00 * 5)

    portfolio_after = db_session.query(Portfolio).filter_by(id=portfolio.id).one()
    aapl = next((inv for inv in portfolio_after.investments if inv.ticker == 'AAPL'), None)
    assert aapl is not None
    assert aapl.quantity == 5

    transactions = transaction_service.get_transactions_by_portfolio_id(portfolio.id)
    assert len(transactions) == 1
    assert transactions[0].transaction_type == 'SELL'
    assert transactions[0].quantity == 5


def test_sell_order_entire_position(setup, db_session, mock_alpha_vantage):
    portfolio = setup['portfolio1']

    trade_service.execute_sell_order(portfolio.id, 'AAPL', 10)

    db_session.expire_all()
    portfolio_after = db_session.query(Portfolio).filter_by(id=portfolio.id).one()
    aapl = next((inv for inv in portfolio_after.investments if inv.ticker == 'AAPL'), None)
    assert aapl is None


def test_sell_order_invalid_portfolio(db_session, mock_alpha_vantage):
    with pytest.raises(trade_service.TradeError) as exc:
        trade_service.execute_sell_order(9999, 'AAPL', 5)
    assert 'does not exist' in str(exc.value)


def test_sell_order_ticker_not_in_portfolio(setup, db_session, mock_alpha_vantage):
    portfolio = setup['portfolio1']

    with pytest.raises(trade_service.TradeError) as exc:
        trade_service.execute_sell_order(portfolio.id, 'MSFT', 5)
    assert 'No investment with ticker' in str(exc.value)


def test_sell_order_insufficient_quantity(setup, db_session, mock_alpha_vantage):
    portfolio = setup['portfolio1']

    with pytest.raises(trade_service.TradeError) as exc:
        trade_service.execute_sell_order(portfolio.id, 'AAPL', 1000)
    assert 'Cannot sell' in str(exc.value)


def test_sell_order_quote_unavailable(setup, db_session, monkeypatch):
    portfolio = setup['portfolio1']
    monkeypatch.setattr(alpha_vantage_client, 'get_quote', lambda _: None)

    with pytest.raises(trade_service.TradeError) as exc:
        trade_service.execute_sell_order(portfolio.id, 'AAPL', 5)
    assert 'Unable to fetch current price' in str(exc.value)
