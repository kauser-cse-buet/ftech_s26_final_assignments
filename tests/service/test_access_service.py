import pytest

import app.service.access_service as access_service
from app.models import Portfolio, User
from app.models.PortfolioAccess import PortfolioAccess


@pytest.fixture
def access_data(db_session):
    owner = User(username='ac_owner', firstname='Owner', lastname='Test', balance=5000.0)
    user_a = User(username='ac_user_a', firstname='User', lastname='A', balance=1000.0)
    user_b = User(username='ac_user_b', firstname='User', lastname='B', balance=1000.0)
    db_session.add_all([owner, user_a, user_b])
    db_session.flush()

    portfolio = Portfolio(name='AC Portfolio', description='Access control test', owner='ac_owner')
    db_session.add(portfolio)
    db_session.flush()

    return {'portfolio_id': portfolio.id, 'owner': 'ac_owner', 'user_a': 'ac_user_a', 'user_b': 'ac_user_b'}


# =============================================================================
# grant_access
# =============================================================================


def test_grant_access_creates_viewer(access_data, db_session):
    pid = access_data['portfolio_id']
    result = access_service.grant_access(pid, access_data['user_a'], 'viewer')
    assert result.role == 'viewer'
    assert result.username == access_data['user_a']
    assert result.portfolio_id == pid


def test_grant_access_creates_manager(access_data, db_session):
    pid = access_data['portfolio_id']
    result = access_service.grant_access(pid, access_data['user_a'], 'manager')
    assert result.role == 'manager'


def test_grant_access_updates_existing_role(access_data, db_session):
    pid = access_data['portfolio_id']
    access_service.grant_access(pid, access_data['user_a'], 'viewer')
    updated = access_service.grant_access(pid, access_data['user_a'], 'manager')
    assert updated.role == 'manager'
    grants = db_session.query(PortfolioAccess).filter_by(portfolio_id=pid, username=access_data['user_a']).all()
    assert len(grants) == 1


def test_grant_access_invalid_role_raises(access_data, db_session):
    with pytest.raises(access_service.AccessError) as exc:
        access_service.grant_access(access_data['portfolio_id'], access_data['user_a'], 'superadmin')
    assert 'Invalid role' in str(exc.value)


def test_grant_access_nonexistent_user_raises(access_data, db_session):
    with pytest.raises(access_service.AccessError) as exc:
        access_service.grant_access(access_data['portfolio_id'], 'nobody', 'viewer')
    assert 'does not exist' in str(exc.value)


# =============================================================================
# revoke_access
# =============================================================================


def test_revoke_access_removes_grant(access_data, db_session):
    pid = access_data['portfolio_id']
    access_service.grant_access(pid, access_data['user_a'], 'viewer')
    access_service.revoke_access(pid, access_data['user_a'])
    result = db_session.query(PortfolioAccess).filter_by(portfolio_id=pid, username=access_data['user_a']).one_or_none()
    assert result is None


def test_revoke_access_nonexistent_raises(access_data, db_session):
    with pytest.raises(access_service.AccessError) as exc:
        access_service.revoke_access(access_data['portfolio_id'], access_data['user_a'])
    assert 'No access grant found' in str(exc.value)


# =============================================================================
# get_access
# =============================================================================


def test_get_access_returns_grant(access_data, db_session):
    pid = access_data['portfolio_id']
    access_service.grant_access(pid, access_data['user_a'], 'manager')
    result = access_service.get_access(pid, access_data['user_a'])
    assert result is not None
    assert result.role == 'manager'


def test_get_access_returns_none_when_not_granted(access_data, db_session):
    result = access_service.get_access(access_data['portfolio_id'], access_data['user_a'])
    assert result is None


# =============================================================================
# is_authorized
# =============================================================================


def test_is_authorized_owner_has_all_roles(access_data, db_session):
    pid = access_data['portfolio_id']
    owner = access_data['owner']
    assert access_service.is_authorized(pid, owner, 'viewer') is True
    assert access_service.is_authorized(pid, owner, 'manager') is True
    assert access_service.is_authorized(pid, owner, 'owner') is True


def test_is_authorized_viewer_can_view(access_data, db_session):
    pid = access_data['portfolio_id']
    access_service.grant_access(pid, access_data['user_a'], 'viewer')
    assert access_service.is_authorized(pid, access_data['user_a'], 'viewer') is True


def test_is_authorized_viewer_cannot_manage(access_data, db_session):
    pid = access_data['portfolio_id']
    access_service.grant_access(pid, access_data['user_a'], 'viewer')
    assert access_service.is_authorized(pid, access_data['user_a'], 'manager') is False


def test_is_authorized_viewer_cannot_own(access_data, db_session):
    pid = access_data['portfolio_id']
    access_service.grant_access(pid, access_data['user_a'], 'viewer')
    assert access_service.is_authorized(pid, access_data['user_a'], 'owner') is False


def test_is_authorized_manager_can_view_and_manage(access_data, db_session):
    pid = access_data['portfolio_id']
    access_service.grant_access(pid, access_data['user_a'], 'manager')
    assert access_service.is_authorized(pid, access_data['user_a'], 'viewer') is True
    assert access_service.is_authorized(pid, access_data['user_a'], 'manager') is True


def test_is_authorized_manager_cannot_own(access_data, db_session):
    pid = access_data['portfolio_id']
    access_service.grant_access(pid, access_data['user_a'], 'manager')
    assert access_service.is_authorized(pid, access_data['user_a'], 'owner') is False


def test_is_authorized_no_grant_returns_false(access_data, db_session):
    assert access_service.is_authorized(access_data['portfolio_id'], access_data['user_a'], 'viewer') is False


def test_is_authorized_portfolio_not_found_returns_false(db_session):
    assert access_service.is_authorized(999999, 'ac_owner', 'viewer') is False


def test_is_authorized_unknown_role_returns_false(access_data, db_session):
    pid = access_data['portfolio_id']
    access_service.grant_access(pid, access_data['user_a'], 'manager')
    assert access_service.is_authorized(pid, access_data['user_a'], 'superadmin') is False


# =============================================================================
# PortfolioAccess model
# =============================================================================


def test_portfolio_access_to_dict(access_data, db_session):
    pid = access_data['portfolio_id']
    grant = access_service.grant_access(pid, access_data['user_a'], 'viewer')
    result = grant.__to_dict__()
    assert result['portfolio_id'] == pid
    assert result['username'] == access_data['user_a']
    assert result['role'] == 'viewer'
    assert 'id' in result
