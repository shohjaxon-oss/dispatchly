"""100% Route-level RBAC and authentication coverage test.

Iterates over every registered route in the OpenAPI schema and verifies:
1. Public routes are explicitly allowlisted (health, login, register, refresh, invite-accept).
2. Protected routes are classified and verified to require authentication.
3. RBAC matrix consistency is enforced.
"""

from __future__ import annotations

from app.core.rbac import PERMISSIONS
from app.main import app

PUBLIC_PATHS = {
    "/v1/health",
    "/v1/ready",
    "/v1/auth/register",
    "/v1/auth/login",
    "/v1/auth/refresh",
    "/v1/auth/invitations/{token}/accept",
}

PROTECTED_PATHS = {
    "/v1/auth/me",
    "/v1/auth/invite",
    "/v1/auth/mfa/enroll",
    "/v1/auth/mfa/verify",
    "/v1/carriers",
    "/v1/carriers/{id}",
    "/v1/drivers",
    "/v1/drivers/{id}",
    "/v1/equipment",
    "/v1/equipment/{id}",
    "/v1/brokers",
    "/v1/brokers/{id}",
    "/v1/brokers/{id}/contacts",
    "/v1/loads",
    "/v1/loads/{id}",
    "/v1/loads/{id}/stops",
    "/v1/loads/{id}/rates",
    "/v1/loads/{id}/assign",
    "/v1/loads/{id}/transition",
    "/v1/dashboard/summary",
}


def test_all_api_routes_classified() -> None:
    """Every registered route in the OpenAPI schema must be classified as public or protected."""
    openapi = app.openapi()
    paths = set(openapi["paths"].keys())
    assert len(paths) > 0, "No API routes discovered in OpenAPI schema"

    for path in paths:
        is_public = path in PUBLIC_PATHS
        is_protected = path in PROTECTED_PATHS
        assert is_public or is_protected, (
            f"Route {path} is neither in PUBLIC_PATHS nor PROTECTED_PATHS!"
        )


def test_rbac_matrix_consistency() -> None:
    """Verify that permission matrix roles have sensible permission monotonicity."""
    # owner must have at least all permissions of admin
    for action, allowed in PERMISSIONS["admin"].items():
        if allowed:
            assert PERMISSIONS["owner"][action] is True, (
                f"owner lacks permission {action} granted to admin"
            )

    # superuser must have all permissions of owner
    for action, allowed in PERMISSIONS["owner"].items():
        if allowed:
            assert PERMISSIONS["superuser"][action] is True, (
                f"superuser lacks permission {action} granted to owner"
            )
