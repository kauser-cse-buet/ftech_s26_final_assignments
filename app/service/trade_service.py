import datetime

from app.db import db
from app.models import Investment, Portfolio, Transaction
from app.service import alpha_vantage_client


class TradeError(Exception):
    pass


class InsufficientFundsError(TradeError):
    pass


def execute_buy_order(portfolio_id: int, ticker: str, quantity: int):
    try:
        if not portfolio_id or not ticker or not quantity or quantity <= 0:
            raise TradeError(
                f'Invalid buy order parameters [portfolio_id={portfolio_id}, ticker={ticker}, quantity={quantity}]'
            )
        portfolio = db.session.query(Portfolio).filter_by(id=portfolio_id).one_or_none()
        if not portfolio:
            raise TradeError(f'Portfolio with id {portfolio_id} does not exist.')
        user = portfolio.user
        if not user:
            raise TradeError(f'User associated with portfolio {portfolio_id} does not exist.')

        security_quote = alpha_vantage_client.get_quote(ticker)
        if not security_quote:
            raise TradeError(f'Security with ticker {ticker} does not exist or market data unavailable.')

        total_cost = security_quote.price * quantity
        if user.balance < total_cost:
            raise InsufficientFundsError('Insufficient funds to complete the purchase.')

        existing_investment = next((inv for inv in portfolio.investments if inv.ticker == ticker), None)
        if existing_investment:
            existing_investment.quantity += quantity
        else:
            portfolio.investments.append(Investment(ticker=ticker, quantity=quantity))

        user.balance -= total_cost
        db.session.add(
            Transaction(
                portfolio_id=portfolio.id,
                username=user.username,
                ticker=ticker,
                quantity=quantity,
                price=security_quote.price,
                transaction_type='BUY',
                date_time=datetime.datetime.now(),
            )
        )
        db.session.flush()
    except Exception as e:
        raise TradeError(f'Failed to execute buy order: {str(e)}')


def execute_sell_order(portfolio_id: int, ticker: str, quantity: int):
    try:
        portfolio = db.session.query(Portfolio).filter_by(id=portfolio_id).one_or_none()
        if not portfolio:
            raise TradeError(f'Portfolio with id {portfolio_id} does not exist.')
        user = portfolio.user
        investment = next((inv for inv in portfolio.investments if inv.ticker == ticker), None)
        if not investment:
            raise TradeError(f'No investment with ticker {ticker} in portfolio {portfolio_id}.')
        if investment.quantity < quantity:
            raise TradeError(
                f'Cannot sell {quantity} shares of {ticker}. Only {investment.quantity} shares available.'
            )

        security_quote = alpha_vantage_client.get_quote(ticker)
        if not security_quote:
            raise TradeError(f'Unable to fetch current price for {ticker} from market data provider.')

        total_proceeds = security_quote.price * quantity
        user.balance += total_proceeds
        if investment.quantity == quantity:
            db.session.delete(investment)
        else:
            investment.quantity -= quantity
        db.session.add(
            Transaction(
                portfolio_id=portfolio.id,
                username=user.username,
                ticker=ticker,
                quantity=quantity,
                price=security_quote.price,
                transaction_type='SELL',
                date_time=datetime.datetime.now(),
            )
        )
        db.session.flush()
    except Exception as e:
        raise TradeError(f'Failed to execute sell order: {str(e)}')
