from flask import Blueprint, current_app, g, jsonify, request

import app.routes.domain.request_schema as request_schema
import app.service.access_service as access_service
import app.service.portfolio_service as portfolio_service
import app.service.trade_service as trade_service
import app.service.transaction_service as transaction_service
import app.service.user_service as user_service
from app.auth import require_auth
from app.db import db
from app.routes.domain import ErrorResponse

portfolio_bp = Blueprint('portfolio', __name__)


def _forbidden(msg='Forbidden'):
    return jsonify({'error_msg': msg, 'request_id': g.get('request_id', 'N/A')}), 403


@portfolio_bp.route('/', methods=['GET'])
@require_auth
def get_all_portfolios():
    current_app.logger.info('Retrieving all portfolios')
    try:
        portfolios = portfolio_service.get_all_portfolios()
        current_app.logger.debug(f'Successfully retrieved {len(portfolios)} portfolios')
        return jsonify([portfolio.__to_dict__() for portfolio in portfolios]), 200
    except Exception as e:
        current_app.logger.error(f'Failed to retrieve portfolios: {str(e)}')
        raise


@portfolio_bp.route('/<int:portfolio_id>', methods=['GET'])
@require_auth
def get_portfolio(portfolio_id):
    current_app.logger.info(f'Retrieving portfolio: {portfolio_id}')
    try:
        portfolio = portfolio_service.get_portfolio_by_id(portfolio_id)
        if portfolio is None:
            current_app.logger.warning(f'Portfolio not found: {portfolio_id}')
            error = ErrorResponse(
                error_msg=f'Portfolio {portfolio_id} not found',
                request_id=g.get('request_id', 'N/A'),
            )
            return jsonify(error.model_dump()), 404
        if not access_service.is_authorized(portfolio_id, g.get('current_user'), 'viewer'):
            return _forbidden()
        current_app.logger.debug(f'Successfully retrieved portfolio: {portfolio_id}')
        return jsonify(portfolio.__to_dict__()), 200
    except Exception as e:
        current_app.logger.error(f'Failed to retrieve portfolio {portfolio_id}: {str(e)}')
        raise


@portfolio_bp.route('/user/<username>', methods=['GET'])
@require_auth
def get_portfolios_by_user(username):
    current_app.logger.info(f'Retrieving portfolios for user: {username}')
    try:
        user = user_service.get_user_by_username(username)
        if user is None:
            current_app.logger.warning(f'User not found: {username}')
            error = ErrorResponse(
                error_msg=f'User {username} not found',
                request_id=g.get('request_id', 'N/A'),
            )
            return jsonify(error.model_dump()), 404
        portfolios = portfolio_service.get_portfolios_by_user(user)
        current_app.logger.debug(f'Successfully retrieved {len(portfolios)} portfolios for user: {username}')
        return jsonify([portfolio.__to_dict__() for portfolio in portfolios]), 200
    except Exception as e:
        current_app.logger.error(f'Failed to retrieve portfolios for user {username}: {str(e)}')
        raise


@portfolio_bp.route('/', methods=['POST'])
@require_auth
def create_portfolio():
    create_portfolio_request = request_schema.CreatePortfolioRequest(**(request.get_json(silent=True) or {}))
    current_user = g.get('current_user')
    if current_user != create_portfolio_request.username:
        return _forbidden('You can only create portfolios for your own account')
    current_app.logger.info(
        f'Creating portfolio: {create_portfolio_request.name} for user: {create_portfolio_request.username}'
    )
    try:
        user = user_service.get_user_by_username(create_portfolio_request.username)
        if user is None:
            current_app.logger.warning(f'User not found: {create_portfolio_request.username}')
            error = ErrorResponse(
                error_msg=f'User {create_portfolio_request.username} not found',
                request_id=g.get('request_id', 'N/A'),
            )
            return jsonify(error.model_dump()), 404
        portfolio_id = portfolio_service.create_portfolio(
            name=create_portfolio_request.name,
            description=create_portfolio_request.description,
            user=user,
        )
        db.session.commit()
        current_app.logger.info(
            f'Successfully created portfolio: {create_portfolio_request.name} (ID: {portfolio_id}) '
            f'for user: {create_portfolio_request.username}'
        )
        return jsonify({'message': 'Portfolio created successfully', 'portfolio_id': portfolio_id}), 201
    except Exception as e:
        current_app.logger.error(
            f'Failed to create portfolio {create_portfolio_request.name} '
            f'for user {create_portfolio_request.username}: {str(e)}'
        )
        raise


@portfolio_bp.route('/<int:portfolio_id>', methods=['DELETE'])
@require_auth
def delete_portfolio(portfolio_id):
    current_app.logger.info(f'Deleting portfolio: {portfolio_id}')
    if not access_service.is_authorized(portfolio_id, g.get('current_user'), 'owner'):
        return _forbidden()
    try:
        portfolio_service.delete_portfolio(portfolio_id)
        db.session.commit()
        current_app.logger.info(f'Successfully deleted portfolio: {portfolio_id}')
        return jsonify({'message': 'Portfolio deleted successfully'}), 200
    except Exception as e:
        current_app.logger.error(f'Failed to delete portfolio {portfolio_id}: {str(e)}')
        raise


@portfolio_bp.route('/<int:portfolio_id>/liquidate/', methods=['POST'])
@require_auth
def liquidate_investment(portfolio_id):
    liquidate_request = request_schema.LiquidateInvestmentRequest(**(request.get_json(silent=True) or {}))
    if not access_service.is_authorized(portfolio_id, g.get('current_user'), 'manager'):
        return _forbidden()
    current_app.logger.info(
        f'Liquidating investment in portfolio {portfolio_id}: '
        f'{liquidate_request.quantity} shares of {liquidate_request.ticker}'
    )
    try:
        trade_service.execute_sell_order(
            portfolio_id=portfolio_id,
            ticker=liquidate_request.ticker,
            quantity=liquidate_request.quantity,
        )
        db.session.commit()
        current_app.logger.info(
            f'Successfully liquidated {liquidate_request.quantity} shares of {liquidate_request.ticker} '
            f'from portfolio {portfolio_id}'
        )
        return jsonify({'message': 'Investment liquidated successfully'}), 200
    except Exception as e:
        current_app.logger.error(
            f'Failed to liquidate {liquidate_request.quantity} shares of {liquidate_request.ticker} '
            f'from portfolio {portfolio_id}: {str(e)}'
        )
        raise


@portfolio_bp.route('/purchase', methods=['POST'])
@require_auth
def execute_purchase_order():
    purchase_request = request_schema.ExecutePurchaseOrderRequest(**(request.get_json(silent=True) or {}))
    if not access_service.is_authorized(purchase_request.portfolio_id, g.get('current_user'), 'manager'):
        return _forbidden()
    current_app.logger.info(
        f'Executing purchase order: {purchase_request.quantity} shares of {purchase_request.ticker} '
        f'for portfolio {purchase_request.portfolio_id}'
    )
    try:
        trade_service.execute_buy_order(
            portfolio_id=purchase_request.portfolio_id,
            ticker=purchase_request.ticker,
            quantity=purchase_request.quantity,
        )
        db.session.commit()
        current_app.logger.info(
            f'Successfully executed purchase order: {purchase_request.quantity} shares of {purchase_request.ticker} '
            f'for portfolio {purchase_request.portfolio_id}'
        )
        return jsonify({'message': 'Purchase order executed successfully'}), 201
    except Exception as e:
        current_app.logger.error(
            f'Failed to execute purchase order for {purchase_request.quantity} shares of {purchase_request.ticker} '
            f'in portfolio {purchase_request.portfolio_id}: {str(e)}'
        )
        raise


@portfolio_bp.route('/<int:portfolio_id>/transactions', methods=['GET'])
@require_auth
def get_portfolio_transactions(portfolio_id):
    if not access_service.is_authorized(portfolio_id, g.get('current_user'), 'viewer'):
        return _forbidden()
    current_app.logger.info(f'Retrieving transactions for portfolio: {portfolio_id}')
    try:
        transactions = transaction_service.get_transactions_by_portfolio_id(portfolio_id)
        current_app.logger.debug(
            f'Successfully retrieved {len(transactions)} transactions for portfolio: {portfolio_id}'
        )
        return jsonify([transaction.__to_dict__() for transaction in transactions]), 200
    except Exception as e:
        current_app.logger.error(f'Failed to retrieve transactions for portfolio {portfolio_id}: {str(e)}')
        raise


@portfolio_bp.route('/<int:portfolio_id>/access', methods=['POST'])
@require_auth
def grant_portfolio_access(portfolio_id):
    grant_request = request_schema.GrantAccessRequest(**(request.get_json(silent=True) or {}))
    if not access_service.is_authorized(portfolio_id, g.get('current_user'), 'owner'):
        return _forbidden()
    current_app.logger.info(
        f'Granting {grant_request.role} access to {grant_request.username} on portfolio {portfolio_id}'
    )
    try:
        access_service.grant_access(portfolio_id, grant_request.username, grant_request.role)
        db.session.commit()
        current_app.logger.info(
            f'Successfully granted {grant_request.role} access to {grant_request.username} '
            f'on portfolio {portfolio_id}'
        )
        return jsonify({
            'message': f'Access granted to {grant_request.username} as {grant_request.role}'
        }), 201
    except Exception as e:
        current_app.logger.error(
            f'Failed to grant access to {grant_request.username} on portfolio {portfolio_id}: {str(e)}'
        )
        raise


@portfolio_bp.route('/<int:portfolio_id>/access/<target_username>', methods=['DELETE'])
@require_auth
def revoke_portfolio_access(portfolio_id, target_username):
    if not access_service.is_authorized(portfolio_id, g.get('current_user'), 'owner'):
        return _forbidden()
    current_app.logger.info(
        f'Revoking access for {target_username} on portfolio {portfolio_id}'
    )
    try:
        access_service.revoke_access(portfolio_id, target_username)
        db.session.commit()
        current_app.logger.info(
            f'Successfully revoked access for {target_username} on portfolio {portfolio_id}'
        )
        return jsonify({'message': f'Access revoked for {target_username}'}), 200
    except Exception as e:
        current_app.logger.error(
            f'Failed to revoke access for {target_username} on portfolio {portfolio_id}: {str(e)}'
        )
        raise
