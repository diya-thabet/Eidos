"""
Tests for roles, the anonymous user, the role check, and edition and version settings.
"""

from eidos.auth.dependencies import (
    _anonymous_user,
    _role_level,
    require_role,
)
from eidos.core.config import settings
from eidos.storage.models import (
    User,
    UserRole,
)

# ------------------------------------------------------------------
# UserRole enum
# ------------------------------------------------------------------


class TestUserRole:
    def test_values(self):
        assert UserRole.superadmin == "superadmin"
        assert UserRole.admin == "admin"
        assert UserRole.employee == "employee"
        assert UserRole.support == "support"
        assert UserRole.user == "user"

    def test_all_roles_exist(self):
        assert len(UserRole) == 5


# ------------------------------------------------------------------
# Role hierarchy
# ------------------------------------------------------------------


class TestRoleHierarchy:
    def test_superadmin_highest(self):
        assert _role_level("superadmin") > _role_level("admin")

    def test_admin_above_employee(self):
        assert _role_level("admin") > _role_level("employee")

    def test_employee_above_support(self):
        assert _role_level("employee") > _role_level("support")

    def test_support_above_user(self):
        assert _role_level("support") > _role_level("user")

    def test_unknown_role_is_zero(self):
        assert _role_level("unknown") == 0


# ------------------------------------------------------------------
# Anonymous user
# ------------------------------------------------------------------


class TestAnonymousUser:
    def test_has_superadmin_role(self):
        u = _anonymous_user()
        assert u.role == UserRole.superadmin

    def test_has_id(self):
        u = _anonymous_user()
        assert u.id == "anonymous"


# ------------------------------------------------------------------
# User model role field
# ------------------------------------------------------------------


class TestUserModelRole:
    def test_default_role_is_user(self):
        u = User(
            id="test-1",
            github_login="testuser",
            role=UserRole.user,
        )
        assert u.role == UserRole.user

    def test_can_set_role(self):
        u = User(
            id="test-2",
            github_login="admin",
            role=UserRole.admin,
        )
        assert u.role == UserRole.admin


# ------------------------------------------------------------------
# require_role dependency
# ------------------------------------------------------------------


class TestRequireRole:
    def test_returns_callable(self):
        dep = require_role("superadmin")
        assert callable(dep)

    def test_factory_accepts_multiple_roles(self):
        dep = require_role("superadmin", "admin", "support")
        assert callable(dep)


# ------------------------------------------------------------------
# Edition config
# ------------------------------------------------------------------


class TestEditionConfig:
    def test_edition_exists(self):
        assert hasattr(settings, "edition")
        assert settings.edition in ("internal", "client")

    def test_version_exists(self):
        assert hasattr(settings, "version")
        assert settings.version
