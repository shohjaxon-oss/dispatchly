"""Public API, Developer Key/Webhook Management, and Export/Import Router (Step 08.8)."""

from __future__ import annotations

import uuid
from collections.abc import Callable
from typing import Annotated, Any

from fastapi import APIRouter, Depends, Header
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import CurrentUser, get_current_user, require_role
from app.db.session import get_session, set_rls_org_id
from app.models.domain import Broker, Load
from app.models.invoicing import Invoice
from app.models.public_api import TenantApiKey, WebhookDeliveryLog, WebhookEndpoint
from app.schemas.public_api import (
    ApiKeyCreatedResponse,
    ApiKeyCreateRequest,
    ApiKeyResponse,
    ExportRequest,
    ExportResponse,
    ImportRequest,
    ImportResponse,
    WebhookDeliveryLogResponse,
    WebhookEndpointCreate,
    WebhookEndpointCreatedResponse,
    WebhookEndpointResponse,
)
from app.services.public_api.service import PublicApiService

router = APIRouter(tags=["public-api"])

# Explicit 100% Scope Matrix for all Public API routes (`/v1/public/*`)
PUBLIC_ROUTE_SCOPE_MATRIX: dict[str, str] = {
    "GET:/v1/public/loads": "loads:read",
    "POST:/v1/public/loads": "loads:write",
    "GET:/v1/public/brokers": "brokers:read",
    "GET:/v1/public/invoices": "invoices:read",
}


def _pub_svc(
    db: Annotated[AsyncSession, Depends(get_session)],
    user: Annotated[CurrentUser, Depends(get_current_user)],
) -> PublicApiService:
    return PublicApiService(db=db, organization_id=user.org_id)


def require_api_scope(scope: str) -> Callable[..., Any]:
    """Dependency enforcing TenantApiKey authentication and explicit route scope."""

    async def _dep(
        db: Annotated[AsyncSession, Depends(get_session)],
        x_api_key: Annotated[str, Header(alias="X-API-Key")] = "",
    ) -> TenantApiKey:
        key_row = await PublicApiService.authenticate_raw_key(db, x_api_key, scope)
        await set_rls_org_id(db, key_row.organization_id)
        return key_row

    return _dep


# ── Developer Portal Management (JWT + Admin/Owner RBAC) ───────────────────────


@router.get("/developer/api-keys", response_model=list[ApiKeyResponse])
async def list_api_keys(
    svc: Annotated[PublicApiService, Depends(_pub_svc)],
    _: Annotated[CurrentUser, Depends(require_role("admin", "owner", "superuser"))],
) -> list[ApiKeyResponse]:
    keys = await svc.list_api_keys()
    return [ApiKeyResponse.model_validate(k) for k in keys]


@router.post("/developer/api-keys", response_model=ApiKeyCreatedResponse, status_code=201)
async def create_api_key(
    body: ApiKeyCreateRequest,
    svc: Annotated[PublicApiService, Depends(_pub_svc)],
    user: Annotated[CurrentUser, Depends(require_role("admin", "owner", "superuser"))],
) -> ApiKeyCreatedResponse:
    key_row, raw_key = await svc.create_api_key(body, actor_id=user.user_id, actor_email=user.email)
    resp = ApiKeyCreatedResponse.model_validate(key_row, from_attributes=True)
    resp.raw_key = raw_key
    return resp


@router.post("/developer/api-keys/{key_id}/rotate", response_model=ApiKeyCreatedResponse)
async def rotate_api_key(
    key_id: uuid.UUID,
    svc: Annotated[PublicApiService, Depends(_pub_svc)],
    user: Annotated[CurrentUser, Depends(require_role("admin", "owner", "superuser"))],
) -> ApiKeyCreatedResponse:
    key_row, raw_key = await svc.rotate_api_key(
        key_id, actor_id=user.user_id, actor_email=user.email
    )
    resp = ApiKeyCreatedResponse.model_validate(key_row, from_attributes=True)
    resp.raw_key = raw_key
    return resp


@router.post("/developer/api-keys/{key_id}/revoke", response_model=ApiKeyResponse)
async def revoke_api_key(
    key_id: uuid.UUID,
    svc: Annotated[PublicApiService, Depends(_pub_svc)],
    user: Annotated[CurrentUser, Depends(require_role("admin", "owner", "superuser"))],
) -> ApiKeyResponse:
    key_row = await svc.revoke_api_key(key_id, actor_id=user.user_id, actor_email=user.email)
    return ApiKeyResponse.model_validate(key_row)


@router.get("/developer/webhooks", response_model=list[WebhookEndpointResponse])
async def list_webhooks(
    svc: Annotated[PublicApiService, Depends(_pub_svc)],
    _: Annotated[CurrentUser, Depends(require_role("admin", "owner", "superuser"))],
) -> list[WebhookEndpointResponse]:
    eps = await svc.list_webhooks()
    return [WebhookEndpointResponse.model_validate(e) for e in eps]


@router.post("/developer/webhooks", response_model=WebhookEndpointCreatedResponse, status_code=201)
async def register_webhook(
    body: WebhookEndpointCreate,
    svc: Annotated[PublicApiService, Depends(_pub_svc)],
    user: Annotated[CurrentUser, Depends(require_role("admin", "owner", "superuser"))],
) -> WebhookEndpointCreatedResponse:
    ep, raw_secret = await svc.register_webhook(body, actor_id=user.user_id, actor_email=user.email)
    return WebhookEndpointCreatedResponse(
        id=ep.id,
        url=ep.url,
        description=ep.description,
        events=ep.events,
        is_active=ep.is_active,
        consecutive_failures=ep.consecutive_failures,
        disabled_reason=ep.disabled_reason,
        last_delivered_at=ep.last_delivered_at,
        created_at=ep.created_at,
        signing_secret=raw_secret,
    )


@router.get(
    "/developer/webhooks/{endpoint_id}/deliveries",
    response_model=list[WebhookDeliveryLogResponse],
)
async def list_webhook_deliveries(
    endpoint_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_session)],
    user: Annotated[CurrentUser, Depends(require_role("admin", "owner", "superuser"))],
) -> list[WebhookDeliveryLogResponse]:
    stmt = (
        select(WebhookDeliveryLog)
        .where(
            WebhookDeliveryLog.organization_id == user.org_id,
            WebhookDeliveryLog.endpoint_id == endpoint_id,
        )
        .order_by(WebhookDeliveryLog.created_at.desc())
        .limit(50)
    )
    logs = list((await db.scalars(stmt)).all())
    return [WebhookDeliveryLogResponse.model_validate(lg) for lg in logs]


@router.post(
    "/developer/webhooks/deliveries/{delivery_id}/replay",
    response_model=WebhookDeliveryLogResponse,
)
async def replay_webhook_delivery(
    delivery_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_session)],
    user: Annotated[CurrentUser, Depends(require_role("admin", "owner", "superuser"))],
) -> WebhookDeliveryLogResponse:
    orig = await db.get(WebhookDeliveryLog, delivery_id)
    if not orig or orig.organization_id != user.org_id:
        from app.schemas.errors import NotFoundError

        raise NotFoundError(f"Delivery log {delivery_id} not found")
    ep = await db.get(WebhookEndpoint, orig.endpoint_id)
    if not ep or ep.organization_id != user.org_id:
        from app.schemas.errors import NotFoundError

        raise NotFoundError("Webhook endpoint not found")
    svc = PublicApiService(db=db, organization_id=user.org_id)
    replayed = await svc.dispatch_webhook_event(
        endpoint=ep,
        event_type=orig.event_type,
        payload=orig.payload,
        attempt=orig.attempt + 1,
    )
    return WebhookDeliveryLogResponse.model_validate(replayed)


@router.post("/developer/export", response_model=ExportResponse)
async def export_tenant_data(
    body: ExportRequest,
    svc: Annotated[PublicApiService, Depends(_pub_svc)],
    user: Annotated[
        CurrentUser, Depends(require_role("dispatcher", "admin", "owner", "superuser"))
    ],
) -> ExportResponse:
    return await svc.export_data(body, actor_id=user.user_id, actor_email=user.email)


@router.post("/developer/import", response_model=ImportResponse)
async def import_tenant_csv(
    body: ImportRequest,
    svc: Annotated[PublicApiService, Depends(_pub_svc)],
    user: Annotated[CurrentUser, Depends(require_role("admin", "owner", "superuser"))],
) -> ImportResponse:
    return await svc.import_csv(body, actor_id=user.user_id, actor_email=user.email)


# ── Public Scoped API (`/v1/public/*`, authenticated via `X-API-Key`) ──────────


@router.get("/public/loads")
async def public_list_loads(
    api_key: Annotated[TenantApiKey, Depends(require_api_scope("loads:read"))],
    db: Annotated[AsyncSession, Depends(get_session)],
) -> list[dict[str, object]]:
    stmt = (
        select(Load)
        .where(Load.organization_id == api_key.organization_id, Load.deleted_at.is_(None))
        .limit(100)
    )
    loads = list((await db.scalars(stmt)).all())
    return [
        {
            "id": str(ld.id),
            "status": ld.status,
            "equipment_type": ld.equipment_type,
            "commodity": ld.commodity,
            "target_rate": float(ld.target_rate) if ld.target_rate is not None else None,
        }
        for ld in loads
    ]


@router.post("/public/loads", status_code=201)
async def public_create_load(
    body: dict[str, object],
    api_key: Annotated[TenantApiKey, Depends(require_api_scope("loads:write"))],
    db: Annotated[AsyncSession, Depends(get_session)],
) -> dict[str, object]:
    ld = Load(
        organization_id=api_key.organization_id,
        equipment_type=str(body.get("equipment_type") or "dry_van"),
        commodity=str(body["commodity"]) if body.get("commodity") else None,
        target_rate=float(body["target_rate"]) if body.get("target_rate") is not None else None,  # type: ignore[arg-type]
    )
    db.add(ld)
    await db.flush()
    return {"id": str(ld.id), "status": ld.status}


@router.get("/public/brokers")
async def public_list_brokers(
    api_key: Annotated[TenantApiKey, Depends(require_api_scope("brokers:read"))],
    db: Annotated[AsyncSession, Depends(get_session)],
) -> list[dict[str, object]]:
    stmt = (
        select(Broker)
        .where(Broker.organization_id == api_key.organization_id, Broker.deleted_at.is_(None))
        .limit(100)
    )
    brokers = list((await db.scalars(stmt)).all())
    return [
        {
            "id": str(b.id),
            "name": b.name,
            "mc_number": b.mc_number,
            "verification_status": b.verification_status,
        }
        for b in brokers
    ]


@router.get("/public/invoices")
async def public_list_invoices(
    api_key: Annotated[TenantApiKey, Depends(require_api_scope("invoices:read"))],
    db: Annotated[AsyncSession, Depends(get_session)],
) -> list[dict[str, object]]:
    stmt = (
        select(Invoice)
        .where(Invoice.organization_id == api_key.organization_id, Invoice.deleted_at.is_(None))
        .limit(100)
    )
    invoices = list((await db.scalars(stmt)).all())
    return [
        {
            "id": str(inv.id),
            "invoice_number": inv.invoice_number,
            "status": inv.status,
            "total_usd": str(inv.total_usd),
        }
        for inv in invoices
    ]
