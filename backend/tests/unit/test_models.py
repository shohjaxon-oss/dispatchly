"""Unit tests for SQLAlchemy models and mixins."""

from __future__ import annotations

import uuid
from datetime import datetime

from app.db.base import SoftDeleteMixin
from app.models.audit import AuditLog, IdempotencyKey, OutboxEvent
from app.models.auth import Membership, Organization, UserAccount


class MockSoftDelete(SoftDeleteMixin):
    def __init__(self) -> None:
        self.deleted_at = None


def test_soft_delete_mixin() -> None:
    obj = MockSoftDelete()
    assert obj.is_deleted is False
    assert obj.deleted_at is None

    obj.soft_delete()
    assert obj.is_deleted is True
    assert isinstance(obj.deleted_at, datetime)


def test_organization_model_defaults() -> None:
    org = Organization(
        name="Tashkent Express LLC",
        slug="tashkent-express",
        plan="free",
        is_active=True,
    )
    assert org.name == "Tashkent Express LLC"
    assert org.slug == "tashkent-express"
    assert org.plan == "free"
    assert org.is_active is True
    assert org.deleted_at is None


def test_user_account_model_defaults() -> None:
    user = UserAccount(
        email="dispatcher@yolbars.app",
        full_name="Alisher Navoiy",
        is_active=True,
        is_superuser=False,
        mfa_enabled=False,
    )
    assert user.email == "dispatcher@yolbars.app"
    assert user.full_name == "Alisher Navoiy"
    assert user.is_active is True
    assert user.is_superuser is False
    assert user.mfa_enabled is False
    assert user.mfa_secret is None


def test_membership_model() -> None:
    user_id = uuid.uuid4()
    org_id = uuid.uuid4()
    mem = Membership(
        user_id=user_id,
        organization_id=org_id,
        role="dispatcher",
        is_owner=False,
        invitation_accepted=False,
    )
    assert mem.user_id == user_id
    assert mem.organization_id == org_id
    assert mem.role == "dispatcher"
    assert mem.is_owner is False
    assert mem.invitation_accepted is False


def test_audit_log_model() -> None:
    org_id = uuid.uuid4()
    actor_id = uuid.uuid4()
    log = AuditLog(
        organization_id=org_id,
        actor_id=actor_id,
        actor_email="dispatcher@yolbars.app",
        action="load.booked",
        resource_type="load",
        resource_id="load-999",
        payload={"rate": 3500, "origin": "Chicago, IL"},
        entry_hash="hash_value_12345",
    )
    assert log.organization_id == org_id
    assert log.action == "load.booked"
    assert log.payload == {"rate": 3500, "origin": "Chicago, IL"}
    assert log.entry_hash == "hash_value_12345"


def test_outbox_event_model() -> None:
    event = OutboxEvent(
        aggregate_type="Load",
        aggregate_id="load-123",
        event_type="LoadCreated",
        payload={"id": "load-123", "rate": 2800},
        attempts=0,
        is_dead_letter=False,
    )
    assert event.aggregate_type == "Load"
    assert event.event_type == "LoadCreated"
    assert event.attempts == 0
    assert event.is_dead_letter is False
    assert event.processed_at is None


def test_idempotency_key_model() -> None:
    key = IdempotencyKey(
        key="idemp_1234567890abcdef",
        request_hash="reqhash_1234",
        response_status=201,
        response_body={"id": "new-resource-id"},
        expires_at="2026-11-26T00:00:00Z",
    )
    assert key.key == "idemp_1234567890abcdef"
    assert key.response_status == 201
    assert key.response_body == {"id": "new-resource-id"}
