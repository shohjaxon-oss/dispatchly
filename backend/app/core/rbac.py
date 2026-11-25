"""RBAC permission matrix — single source of truth.

Each entry: (role, method, path_pattern) → allowed: bool

Used by:
  - FastAPI route decorators (require_role)
  - RBAC matrix tests (100% route coverage)
"""

from __future__ import annotations

# Roles in ascending privilege order
ROLES: list[str] = ["viewer", "dispatcher", "admin", "owner", "superuser"]

# Permission matrix: (role, action) → bool
# Action = f"{METHOD}:{resource}"
PERMISSIONS: dict[str, dict[str, bool]] = {
    "viewer": {
        "GET:loads": True,
        "GET:loads/{id}": True,
        "GET:market-intel": True,
        "GET:me": True,
        "POST:auth/login": True,
        "POST:auth/register": True,
        "POST:auth/refresh": True,

        # Denied
        "POST:loads": False,
        "PUT:loads/{id}": False,
        "DELETE:loads/{id}": False,
        "POST:auth/invite": False,
        "GET:admin/*": False,
        "PUT:org/*": False,
    },
    "dispatcher": {
        "GET:loads": True,
        "GET:loads/{id}": True,
        "POST:loads": True,
        "PUT:loads/{id}": True,
        "DELETE:loads/{id}": False,  # dispatchers can't delete
        "GET:market-intel": True,
        "GET:me": True,
        "POST:auth/login": True,
        "POST:auth/register": True,
        "POST:auth/refresh": True,
        "POST:auth/invite": False,
        "GET:admin/*": False,
        "PUT:org/*": False,
    },
    "admin": {
        "GET:loads": True,
        "GET:loads/{id}": True,
        "POST:loads": True,
        "PUT:loads/{id}": True,
        "DELETE:loads/{id}": True,
        "GET:market-intel": True,
        "GET:me": True,
        "POST:auth/login": True,
        "POST:auth/register": True,
        "POST:auth/refresh": True,
        "POST:auth/invite": True,
        "GET:admin/*": False,  # admin ≠ superuser
        "PUT:org/*": True,
    },
    "owner": {
        "GET:loads": True,
        "GET:loads/{id}": True,
        "POST:loads": True,
        "PUT:loads/{id}": True,
        "DELETE:loads/{id}": True,
        "GET:market-intel": True,
        "GET:me": True,
        "POST:auth/login": True,
        "POST:auth/register": True,
        "POST:auth/refresh": True,
        "POST:auth/invite": True,
        "GET:admin/*": False,
        "PUT:org/*": True,
    },
    "superuser": {
        "GET:loads": True,
        "GET:loads/{id}": True,
        "POST:loads": True,
        "PUT:loads/{id}": True,
        "DELETE:loads/{id}": True,
        "GET:market-intel": True,
        "GET:me": True,
        "POST:auth/login": True,
        "POST:auth/register": True,
        "POST:auth/refresh": True,
        "POST:auth/invite": True,
        "GET:admin/*": True,
        "PUT:org/*": True,
    },
}


def can(role: str, action: str) -> bool:
    """Return True if the given role is permitted to perform action."""
    if role not in PERMISSIONS:
        return False
    return PERMISSIONS[role].get(action, False)
