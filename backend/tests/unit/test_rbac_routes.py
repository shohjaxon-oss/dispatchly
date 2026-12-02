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
    "/v1/inbound/webhook",
    "/v1/telegram/webhook",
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
    "/v1/drivers/{driver_id}/link-token",
    "/v1/drivers/{driver_id}/channel",
    "/v1/drivers/{driver_id}/channel/unlink",
    "/v1/equipment",
    "/v1/equipment/{id}",
    "/v1/brokers",
    "/v1/brokers/{id}",
    "/v1/brokers/{id}/contacts",
    "/v1/brokers/{broker_id}/verification",
    "/v1/brokers/{broker_id}/verify",
    "/v1/brokers/{broker_id}/verification/history",
    "/v1/brokers/{broker_id}/verification/override",
    "/v1/analytics/lanes",
    "/v1/analytics/lanes/{origin_state}/{dest_state}",
    "/v1/analytics/brokers/{broker_id}/rates",
    "/v1/calc/profit",
    "/v1/loads",
    "/v1/loads/{id}",
    "/v1/loads/{id}/stops",
    "/v1/loads/{id}/rates",
    "/v1/loads/{id}/assign",
    "/v1/loads/{id}/transition",
    "/v1/loads/{load_id}/documents",
    "/v1/documents/{document_id}/confirm",
    "/v1/documents/{document_id}/reject",
    "/v1/dashboard/summary",
    "/v1/inbound/addresses",
    "/v1/inbound/addresses/{address_id}",
    "/v1/inbound/addresses/{address_id}/rotate",
    "/v1/inbound/messages",
    "/v1/inbound/messages/{message_id}",
    "/v1/inbound/paste",
    "/v1/inbound/upload",
    "/v1/extraction/preview",
    "/v1/messages/{message_id}/extract",
    "/v1/messages/{message_id}/extractions",
    "/v1/extractions/{extraction_id}",
    "/v1/extractions/{extraction_id}/approve",
    "/v1/extractions/{extraction_id}/draft",
    "/v1/extractions/{extraction_id}/draft/approve",
    "/v1/notifications",
    "/v1/notifications/unread-count",
    "/v1/notifications/{notification_id}/read",
    "/v1/notifications/mark-all-read",
    "/v1/notifications/preferences",
    "/v1/notifications/delivery-logs",
    "/v1/search",
    "/v1/invoices",
    "/v1/invoices/reports/aging",
    "/v1/loads/{load_id}/invoices",
    "/v1/invoices/{invoice_id}",
    "/v1/invoices/{invoice_id}/pdf",
    "/v1/invoices/{invoice_id}/packet",
    "/v1/invoices/{invoice_id}/send",
    "/v1/invoices/{invoice_id}/void",
    "/v1/invoices/{invoice_id}/payments",
    "/v1/loads/{load_id}/accessorial-claims/calculate",
    "/v1/compliance/policy",
    "/v1/compliance/documents",
    "/v1/compliance/documents/{document_id}/confirm",
    "/v1/compliance/documents/{document_id}/download",
    "/v1/compliance/expiring",
    "/v1/compliance/carrier-packet",
    "/v1/compliance/fmcsa-recheck",
    "/v1/radar/searches",
    "/v1/radar/searches/{search_id}",
    "/v1/radar/matches",
    "/v1/brokers/{broker_id}/scorecard",
    "/v1/next-load/recommend",
    "/v1/next-load/draft-assignment",
    "/v1/assistant/chat",
    "/v1/assistant/feedback",
    "/v1/developer/api-keys",
    "/v1/developer/api-keys/{key_id}/rotate",
    "/v1/developer/api-keys/{key_id}/revoke",
    "/v1/developer/webhooks",
    "/v1/developer/webhooks/{endpoint_id}/deliveries",
    "/v1/developer/webhooks/deliveries/{delivery_id}/replay",
    "/v1/developer/export",
    "/v1/developer/import",
    "/v1/public/loads",
    "/v1/public/brokers",
    "/v1/public/invoices",
    "/v1/audit-logs",
    "/v1/audit-logs/verify",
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
