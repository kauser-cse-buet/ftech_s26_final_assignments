from flask import Blueprint, current_app, jsonify, request

import app.routes.domain.request_schema as request_schema
import app.service.trade_service as trade_service
from app.auth import require_auth
from app.db import db

trade_bp = Blueprint('trade', __name__)


@trade_bp.route('/buy', methods=['POST'])
@require_auth
def buy():
    buy_request = request_schema.BuyOrderRequest(**(request.get_json(silent=True) or {}))
    current_app.logger.info(
        f'Buy order: {buy_request.quantity} shares of {buy_request.ticker} for portfolio {buy_request.portfolio_id}'
    )
    try:
        trade_service.execute_buy_order(
            portfolio_id=buy_request.portfolio_id,
            ticker=buy_request.ticker,
            quantity=buy_request.quantity,
        )
        db.session.commit()
        current_app.logger.info(
            f'Buy order executed: {buy_request.quantity} x {buy_request.ticker} in portfolio {buy_request.portfolio_id}'
        )
        return jsonify({'message': 'Buy order executed successfully'}), 201
    except Exception as e:
        current_app.logger.error(f'Buy order failed: {str(e)}')
        raise


@trade_bp.route('/sell', methods=['POST'])
@require_auth
def sell():
    sell_request = request_schema.SellOrderRequest(**(request.get_json(silent=True) or {}))
    current_app.logger.info(
        f'Sell order: {sell_request.quantity} shares of {sell_request.ticker} from portfolio {sell_request.portfolio_id}'
    )
    try:
        trade_service.execute_sell_order(
            portfolio_id=sell_request.portfolio_id,
            ticker=sell_request.ticker,
            quantity=sell_request.quantity,
        )
        db.session.commit()
        current_app.logger.info(
            f'Sell order executed: {sell_request.quantity} x {sell_request.ticker} from portfolio {sell_request.portfolio_id}'
        )
        return jsonify({'message': 'Sell order executed successfully'}), 200
    except Exception as e:
        current_app.logger.error(f'Sell order failed: {str(e)}')
        raise
