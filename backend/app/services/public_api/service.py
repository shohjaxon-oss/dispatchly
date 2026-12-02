"""Public API Key Management, HMAC Webhook Delivery, and Export/Import Service (Step 08.8)."""

from __future__ import annotations

import csv
import hashlib
import hmac
import io
import json
import secrets
import time
import uuid
from collections import defaultdict
from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from typing import Any

import httpx
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import decrypt_field, encrypt_field
from app.models.domain import Broker, Load
from app.models.invoicing import Invoice
from app.models.public_api import TenantApiKey, WebhookDeliveryLog, WebhookEndpoint
from app.schemas.errors import (
    ForbiddenError,
    NotFoundError,
    RateLimitError,
    UnauthorizedError,
    ValidationError,
)
from app.schemas.public_api import (
    ApiKeyCreateRequest,
    ExportRequest,
    ExportResponse,
    ImportRequest,
    ImportResponse,
    ImportRowIssue,
    WebhookEndpointCreate,
)
from app.services.audit_service import AuditService
from app.services.notification.service import NotificationService
from app.services.public_api.ssrf import validate_webhook_url_ssrf

PUBLIC_API_SCOPES: frozenset[str] = frozenset(
    {
        "loads:read",
        "loads:write",
        "brokers:read",
        "brokers:write",
        "invoices:read",
        "webhooks:manage",
        "export:read",
        "import:write",
    }
)

WEBHOOK_EVENT_CATALOG: frozenset[str] = frozenset(
    {
        "load.created",
        "load.status_changed",
        "document.added",
        "invoice.paid",
        "compliance.expiring",
    }
)

MAX_WEBHOOK_CONSECUTIVE_FAILURES = 5
SYNC_EXPORT_ROW_THRESHOLD = 5000

# In-memory per-key sliding-window timestamps (seconds)
_KEY_RATE_BUCKETS: dict[uuid.UUID, list[float]] = defaultdict(list)


def hash_api_key(raw_key: str) -> str:
    return hashlib.sha256(raw_key.encode("utf-8")).hexdigest()


def sign_webhook_payload(secret: str, timestamp: int, payload_json: str) -> str:
    """Compute replay-protected HMAC-SHA256 header `t={ts},v1={sig}`."""
    signed_msg = f"{timestamp}.{payload_json}".encode()
    digest = hmac.new(secret.encode("utf-8"), signed_msg, hashlib.sha256).hexdigest()
    return f"t={timestamp},v1={digest}"


def verify_webhook_signature(
    secret: str,
    header_value: str,
    payload_json: str,
    *,
    tolerance_seconds: int = 300,
    now_ts: int | None = None,
) -> bool:
    """Verify `X-Dispatchly-Signature` header with replay window tolerance."""
    parts = {}
    for piece in header_value.split(","):
        if "=" in piece:
            k, v = piece.strip().split("=", 1)
            parts[k] = v
    if "t" not in parts or "v1" not in parts:
        return False
    try:
        ts = int(parts["t"])
    except ValueError:
        return False
    ref = now_ts if now_ts is not None else int(time.time())
    if abs(ref - ts) > tolerance_seconds:
        return False
    expected = sign_webhook_payload(secret, ts, payload_json)
    exp_v1 = expected.split("v1=", 1)[1]
    return hmac.compare_digest(parts["v1"], exp_v1)


class PublicApiService:
    """Manages tenant API keys, HMAC outgoing webhooks, and audited CSV/JSON export/import."""

    def __init__(self, db: AsyncSession, organization_id: uuid.UUID) -> None:
        self.db = db
        self.org_id = organization_id
        self.audit = AuditService(db)

    # ── API Keys ───────────────────────────────────────────────────────────────

    async def create_api_key(
        self,
        req: ApiKeyCreateRequest,
        *,
        actor_id: uuid.UUID | None = None,
        actor_email: str | None = None,
    ) -> tuple[TenantApiKey, str]:
        invalid = [s for s in req.scopes if s not in PUBLIC_API_SCOPES]
        if invalid:
            raise ValidationError(f"Unsupported API scope(s): {', '.join(invalid)}")

        raw_secret = f"dsp_live_{secrets.token_urlsafe(32)}"
        key_prefix = raw_secret[:16]
        key_hash = hash_api_key(raw_secret)

        key_row = TenantApiKey(
            organization_id=self.org_id,
            name=req.name,
            key_prefix=key_prefix,
            key_hash=key_hash,
            scopes=sorted(set(req.scopes)),
            rate_limit_per_min=req.rate_limit_per_min,
            created_by=actor_id,
        )
        self.db.add(key_row)
        await self.db.flush()

        # NEVER store or log raw_secret in audit payload
        await self.audit.log_action(
            organization_id=self.org_id,
            action="api_key.created",
            resource_type="tenant_api_key",
            resource_id=str(key_row.id),
            actor_id=actor_id,
            actor_email=actor_email,
            payload={"name": req.name, "key_prefix": key_prefix, "scopes": key_row.scopes},
        )
        return key_row, raw_secret

    async def list_api_keys(self) -> list[TenantApiKey]:
        stmt = (
            select(TenantApiKey)
            .where(TenantApiKey.organization_id == self.org_id)
            .order_by(TenantApiKey.created_at.desc())
        )
        return list((await self.db.scalars(stmt)).all())

    async def revoke_api_key(
        self,
        key_id: uuid.UUID,
        *,
        actor_id: uuid.UUID | None = None,
        actor_email: str | None = None,
    ) -> TenantApiKey:
        key_row = await self.db.get(TenantApiKey, key_id)
        if not key_row or key_row.organization_id != self.org_id:
            raise NotFoundError(f"API key {key_id} not found")
        if key_row.revoked_at is None:
            key_row.revoked_at = datetime.now(UTC)
            await self.db.flush()
            await self.audit.log_action(
                organization_id=self.org_id,
                action="api_key.revoked",
                resource_type="tenant_api_key",
                resource_id=str(key_row.id),
                actor_id=actor_id,
                actor_email=actor_email,
                payload={"key_prefix": key_row.key_prefix},
            )
        return key_row

    async def rotate_api_key(
        self,
        key_id: uuid.UUID,
        *,
        actor_id: uuid.UUID | None = None,
        actor_email: str | None = None,
    ) -> tuple[TenantApiKey, str]:
        old = await self.revoke_api_key(key_id, actor_id=actor_id, actor_email=actor_email)
        return await self.create_api_key(
            ApiKeyCreateRequest(
                name=f"{old.name} (rotated)",
                scopes=list(old.scopes),
                rate_limit_per_min=old.rate_limit_per_min,
            ),
            actor_id=actor_id,
            actor_email=actor_email,
        )

    @classmethod
    async def authenticate_raw_key(
        cls,
        db: AsyncSession,
        raw_key: str,
        required_scope: str,
    ) -> TenantApiKey:
        """Authenticate an `X-API-Key`, enforce per-key rate limit, and verify scope."""
        if not raw_key or not raw_key.startswith("dsp_live_"):
            raise UnauthorizedError("Invalid or missing API key.")

        computed = hash_api_key(raw_key)
        stmt = select(TenantApiKey).where(TenantApiKey.key_hash == computed)
        key_row = await db.scalar(stmt)
        if not key_row or not hmac.compare_digest(key_row.key_hash, computed):
            raise UnauthorizedError("Invalid API key.")
        if key_row.revoked_at is not None:
            raise UnauthorizedError("API key has been revoked.")

        # Per-key rate limit
        now_ts = time.monotonic()
        bucket = _KEY_RATE_BUCKETS[key_row.id]
        bucket[:] = [t for t in bucket if now_ts - t < 60.0]
        if len(bucket) >= key_row.rate_limit_per_min:
            raise RateLimitError(f"API key rate limit ({key_row.rate_limit_per_min}/min) exceeded.")
        bucket.append(now_ts)

        if required_scope not in (key_row.scopes or []):
            raise ForbiddenError(f"API key lacks required scope '{required_scope}'.")

        key_row.last_used_at = datetime.now(UTC)
        await db.flush()
        return key_row

    # ── Webhooks ───────────────────────────────────────────────────────────────

    async def register_webhook(
        self,
        req: WebhookEndpointCreate,
        *,
        resolver: Callable[[str], list[str]] | None = None,
        actor_id: uuid.UUID | None = None,
        actor_email: str | None = None,
    ) -> tuple[WebhookEndpoint, str]:
        validate_webhook_url_ssrf(req.url, resolver=resolver)
        bad_events = [e for e in req.events if e not in WEBHOOK_EVENT_CATALOG]
        if bad_events:
            raise ValidationError(f"Unsupported webhook event(s): {', '.join(bad_events)}")

        raw_secret = f"whsec_{secrets.token_hex(24)}"
        encrypted = encrypt_field(raw_secret)

        ep = WebhookEndpoint(
            organization_id=self.org_id,
            url=req.url,
            description=req.description,
            secret_encrypted=encrypted,
            events=sorted(set(req.events)),
            is_active=True,
            consecutive_failures=0,
            created_by=actor_id,
        )
        self.db.add(ep)
        await self.db.flush()

        await self.audit.log_action(
            organization_id=self.org_id,
            action="webhook.registered",
            resource_type="webhook_endpoint",
            resource_id=str(ep.id),
            actor_id=actor_id,
            actor_email=actor_email,
            payload={"url": ep.url, "events": ep.events},
        )
        return ep, raw_secret

    async def list_webhooks(self) -> list[WebhookEndpoint]:
        stmt = select(WebhookEndpoint).where(WebhookEndpoint.organization_id == self.org_id)
        return list((await self.db.scalars(stmt)).all())

    async def dispatch_webhook_event(
        self,
        *,
        endpoint: WebhookEndpoint,
        event_type: str,
        payload: dict[str, Any],
        http_client: httpx.AsyncClient | None = None,
        resolver: Callable[[str], list[str]] | None = None,
        attempt: int = 1,
    ) -> WebhookDeliveryLog:
        """Deliver an HMAC-signed webhook payload with SSRF re-check, backoff, and auto-disable."""
        event_id = uuid.uuid4().hex
        log = WebhookDeliveryLog(
            organization_id=self.org_id,
            endpoint_id=endpoint.id,
            event_type=event_type,
            event_id=event_id,
            payload=payload,
            attempt=attempt,
            status="queued",
        )
        self.db.add(log)

        if not endpoint.is_active:
            log.status = "failed"
            log.error_message = f"Endpoint disabled: {endpoint.disabled_reason}"
            await self.db.flush()
            return log

        # Re-validate SSRF / DNS rebinding right before connection
        try:
            validate_webhook_url_ssrf(endpoint.url, resolver=resolver)
        except ValidationError as ssrf_err:
            log.status = "dead_letter"
            log.error_message = f"SSRF check blocked delivery: {ssrf_err.detail}"
            endpoint.is_active = False
            endpoint.disabled_reason = log.error_message[:255]
            await self.db.flush()
            return log

        secret = decrypt_field(endpoint.secret_encrypted)
        body_json = json.dumps(
            {"event_id": event_id, "event_type": event_type, "data": payload},
            separators=(",", ":"),
            sort_keys=True,
        )
        sig_header = sign_webhook_payload(secret, int(time.time()), body_json)

        try:
            client = http_client or httpx.AsyncClient(timeout=5.0, follow_redirects=False)
            try:
                resp = await client.post(
                    endpoint.url,
                    content=body_json,
                    headers={
                        "Content-Type": "application/json",
                        "X-Dispatchly-Signature": sig_header,
                        "X-Dispatchly-Event": event_type,
                        "X-Dispatchly-Delivery": event_id,
                    },
                    follow_redirects=False,
                )
            finally:
                if http_client is None:
                    await client.aclose()

            log.http_status = resp.status_code
            if 200 <= resp.status_code < 300:
                log.status = "delivered"
                log.delivered_at = datetime.now(UTC)
                endpoint.consecutive_failures = 0
                endpoint.last_delivered_at = log.delivered_at
            else:
                raise RuntimeError(f"HTTP {resp.status_code}")
        except Exception as err:
            endpoint.consecutive_failures += 1
            log.error_message = str(err)[:500]
            backoff_sec = min(3600, (2**attempt) * 30)
            if endpoint.consecutive_failures >= MAX_WEBHOOK_CONSECUTIVE_FAILURES:
                log.status = "dead_letter"
                endpoint.is_active = False
                endpoint.disabled_reason = (
                    f"Auto-disabled after {MAX_WEBHOOK_CONSECUTIVE_FAILURES} consecutive failures"
                )
                await NotificationService(self.db).emit_event(
                    event_type="job_failed",
                    organization_id=self.org_id,
                    title=f"Webhook endpoint auto-disabled ({endpoint.url})",
                    body=endpoint.disabled_reason,
                    resource_id=str(endpoint.id),
                    state="disabled",
                )
            else:
                log.status = "failed"
                log.next_retry_at = datetime.now(UTC) + timedelta(seconds=backoff_sec)

        await self.db.flush()
        return log

    # ── Export / Import ────────────────────────────────────────────────────────

    async def export_data(
        self,
        req: ExportRequest,
        *,
        actor_id: uuid.UUID | None = None,
        actor_email: str | None = None,
    ) -> ExportResponse:
        rows: list[dict[str, Any]] = []
        if req.entity == "loads":
            stmt = (
                select(Load)
                .where(Load.organization_id == self.org_id, Load.deleted_at.is_(None))
                .limit(req.limit)
            )
            for ld in (await self.db.scalars(stmt)).all():
                rows.append(
                    {
                        "id": str(ld.id),
                        "status": ld.status,
                        "equipment_type": ld.equipment_type,
                        "commodity": ld.commodity or "",
                        "target_rate": str(ld.target_rate or ""),
                    }
                )
        elif req.entity == "brokers":
            broker_stmt = (
                select(Broker)
                .where(Broker.organization_id == self.org_id, Broker.deleted_at.is_(None))
                .limit(req.limit)
            )
            for b in (await self.db.scalars(broker_stmt)).all():
                rows.append(
                    {
                        "id": str(b.id),
                        "name": b.name,
                        "mc_number": b.mc_number or "",
                        "verification_status": b.verification_status,
                    }
                )
        elif req.entity == "invoices":
            inv_stmt = (
                select(Invoice)
                .where(Invoice.organization_id == self.org_id, Invoice.deleted_at.is_(None))
                .limit(req.limit)
            )
            for inv in (await self.db.scalars(inv_stmt)).all():
                rows.append(
                    {
                        "id": str(inv.id),
                        "invoice_number": inv.invoice_number,
                        "status": inv.status,
                        "total_usd": str(inv.total_usd),
                        "amount_paid_usd": str(inv.amount_paid_usd),
                    }
                )

        await self.audit.log_action(
            organization_id=self.org_id,
            action="public_api.export",
            resource_type=req.entity,
            actor_id=actor_id,
            actor_email=actor_email,
            payload={"format": req.format, "row_count": len(rows)},
        )

        if len(rows) > SYNC_EXPORT_ROW_THRESHOLD:
            return ExportResponse(
                entity=req.entity,
                format=req.format,
                row_count=len(rows),
                async_job_queued=True,
                content=None,
            )

        if req.format == "json":
            content = json.dumps(rows, indent=2)
        else:
            buf = io.StringIO()
            fieldnames = list(rows[0].keys()) if rows else ["id"]
            writer = csv.DictWriter(buf, fieldnames=fieldnames)
            writer.writeheader()
            for r in rows:
                writer.writerow(r)
            content = buf.getvalue()

        return ExportResponse(
            entity=req.entity,
            format=req.format,
            row_count=len(rows),
            async_job_queued=False,
            content=content,
        )

    async def import_csv(
        self,
        req: ImportRequest,
        *,
        actor_id: uuid.UUID | None = None,
        actor_email: str | None = None,
    ) -> ImportResponse:
        reader = csv.DictReader(io.StringIO(req.csv_content))
        total = 0
        valid_records: list[dict[str, Any]] = []
        errors: list[ImportRowIssue] = []

        for idx, row in enumerate(reader, start=1):
            total += 1
            if req.entity == "brokers":
                name = (row.get("name") or "").strip()
                if not name:
                    errors.append(ImportRowIssue(row_number=idx, error="Missing required 'name'"))
                    continue
                valid_records.append(
                    {
                        "name": name,
                        "mc_number": (row.get("mc_number") or "").strip() or None,
                    }
                )
            elif req.entity == "loads":
                equip = (row.get("equipment_type") or "dry_van").strip().lower()
                rate_raw = (row.get("target_rate") or "").strip()
                rate_val: float | None = None
                if rate_raw:
                    try:
                        rate_val = float(rate_raw)
                        if rate_val < 0:
                            raise ValueError("negative")
                    except ValueError:
                        errors.append(
                            ImportRowIssue(
                                row_number=idx, error=f"Invalid target_rate '{rate_raw}'"
                            )
                        )
                        continue
                valid_records.append(
                    {
                        "equipment_type": equip,
                        "commodity": (row.get("commodity") or "").strip() or None,
                        "target_rate": rate_val,
                    }
                )

        created = 0
        if not req.dry_run:
            for rec in valid_records:
                if req.entity == "brokers":
                    self.db.add(Broker(organization_id=self.org_id, **rec))
                else:
                    self.db.add(Load(organization_id=self.org_id, **rec))
                created += 1
            await self.db.flush()

        await self.audit.log_action(
            organization_id=self.org_id,
            action="public_api.import",
            resource_type=req.entity,
            actor_id=actor_id,
            actor_email=actor_email,
            payload={
                "dry_run": req.dry_run,
                "total": total,
                "valid": len(valid_records),
                "created": created,
            },
        )
        return ImportResponse(
            entity=req.entity,
            dry_run=req.dry_run,
            total_rows=total,
            valid_rows=len(valid_records),
            created_rows=created,
            errors=errors,
            preview=valid_records[:10],
        )
