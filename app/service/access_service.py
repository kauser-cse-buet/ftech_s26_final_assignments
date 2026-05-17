from __future__ import annotations

from app.db import db
from app.models.PortfolioAccess import PortfolioAccess

VALID_ROLES = ('viewer', 'manager')


class AccessError(Exception):
    pass


def grant_access(portfolio_id: int, username: str, role: str) -> PortfolioAccess:
    if role not in VALID_ROLES:
        raise AccessError(f'Invalid role "{role}". Must be one of {VALID_ROLES}')
    from app.models import User
    user = db.session.query(User).filter_by(username=username).one_or_none()
    if not user:
        raise AccessError(f'User {username} does not exist')
    existing = db.session.query(PortfolioAccess).filter_by(
        portfolio_id=portfolio_id, username=username
    ).one_or_none()
    if existing:
        existing.role = role
        db.session.flush()
        return existing
    access = PortfolioAccess(portfolio_id=portfolio_id, username=username, role=role)
    db.session.add(access)
    db.session.flush()
    return access


def revoke_access(portfolio_id: int, username: str) -> None:
    access = db.session.query(PortfolioAccess).filter_by(
        portfolio_id=portfolio_id, username=username
    ).one_or_none()
    if not access:
        raise AccessError(f'No access grant found for user {username} on portfolio {portfolio_id}')
    db.session.delete(access)
    db.session.flush()


def get_access(portfolio_id: int, username: str) -> PortfolioAccess | None:
    return db.session.query(PortfolioAccess).filter_by(
        portfolio_id=portfolio_id, username=username
    ).one_or_none()


def is_authorized(portfolio_id: int, username: str, required_role: str) -> bool:
    """Return True if username has at least required_role access to the portfolio.

    Roles in ascending order: viewer < manager < owner.
    required_role='owner' means only the portfolio owner is authorized.
    required_role='manager' means owner or manager.
    required_role='viewer' means owner, manager, or viewer.
    """
    from app.models import Portfolio
    portfolio = db.session.query(Portfolio).filter_by(id=portfolio_id).one_or_none()
    if not portfolio:
        return False
    if portfolio.owner == username:
        return True
    if required_role == 'owner':
        return False
    access = db.session.query(PortfolioAccess).filter_by(
        portfolio_id=portfolio_id, username=username
    ).one_or_none()
    if not access:
        return False
    if required_role == 'viewer':
        return access.role in ('viewer', 'manager')
    if required_role == 'manager':
        return access.role == 'manager'
    return False
