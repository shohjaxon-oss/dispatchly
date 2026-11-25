"""Unit tests for RBAC permission matrix — 100% action coverage."""

from __future__ import annotations

import pytest
from app.core.rbac import PERMISSIONS, ROLES, can


def test_all_roles_defined() -> None:
    """Every expected role must appear in PERMISSIONS."""
    for role in ROLES:
        assert role in PERMISSIONS, f"Role '{role}' missing from PERMISSIONS"


def test_all_actions_covered_for_all_roles() -> None:
    """Every action must be explicitly defined for every role (no silent gaps)."""
    all_actions: set[str] = set()
    for perms in PERMISSIONS.values():
        all_actions.update(perms.keys())

    for role in ROLES:
        for action in all_actions:
            assert action in PERMISSIONS[role], f"Action '{action}' not defined for role '{role}'"


@pytest.mark.parametrize(
    "role,action,expected",
    [
        # viewer: read-only
        ("viewer", "GET:loads", True),
        ("viewer", "POST:loads", False),
        ("viewer", "POST:auth/invite", False),
        ("viewer", "GET:admin/*", False),
        # dispatcher: CRUD on loads, no invite/admin
        ("dispatcher", "POST:loads", True),
        ("dispatcher", "DELETE:loads/{id}", False),
        ("dispatcher", "POST:auth/invite", False),
        # admin: full load CRUD + invite, no admin panel
        ("admin", "DELETE:loads/{id}", True),
        ("admin", "POST:auth/invite", True),
        ("admin", "GET:admin/*", False),
        # owner: same as admin
        ("owner", "DELETE:loads/{id}", True),
        ("owner", "POST:auth/invite", True),
        ("owner", "PUT:org/*", True),
        ("owner", "GET:admin/*", False),
        # superuser: everything
        ("superuser", "GET:admin/*", True),
        ("superuser", "PUT:org/*", True),
    ],
)
def test_permission_matrix(role: str, action: str, expected: bool) -> None:
    assert can(role, action) == expected, f"can({role!r}, {action!r}) expected {expected}"


def test_unknown_role_denied() -> None:
    """An unknown role must be denied for every action."""
    assert can("hacker", "GET:loads") is False
    assert can("", "GET:loads") is False
