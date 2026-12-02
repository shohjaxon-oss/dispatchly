"""v1 API router — aggregates all sub-routers."""

from __future__ import annotations

from fastapi import APIRouter

from app.api.v1.analytics import router as analytics_router
from app.api.v1.assistant import router as assistant_router
from app.api.v1.audit import router as audit_router
from app.api.v1.auth import router as auth_router
from app.api.v1.brokers import router as brokers_router
from app.api.v1.calculator import router as calculator_router
from app.api.v1.carriers import router as carriers_router
from app.api.v1.compliance import router as compliance_router
from app.api.v1.dashboard import router as dashboard_router
from app.api.v1.documents import router as documents_router
from app.api.v1.drivers import router as drivers_router
from app.api.v1.equipment import router as equipment_router
from app.api.v1.extraction import router as extraction_router
from app.api.v1.health import router as health_router
from app.api.v1.inbound import router as inbound_router
from app.api.v1.invoicing import router as invoicing_router
from app.api.v1.loads import router as loads_router
from app.api.v1.next_load import router as next_load_router
from app.api.v1.notifications import router as notifications_router
from app.api.v1.public_api import router as public_api_router
from app.api.v1.radar import router as radar_router
from app.api.v1.search import router as search_router
from app.api.v1.telegram import router as telegram_router
from app.api.v1.verification import router as verification_router

router = APIRouter()
router.include_router(health_router)
router.include_router(auth_router)
router.include_router(carriers_router)
router.include_router(drivers_router)
router.include_router(equipment_router)
router.include_router(brokers_router)
router.include_router(verification_router)
router.include_router(calculator_router)
router.include_router(analytics_router)
router.include_router(loads_router)
router.include_router(dashboard_router)
router.include_router(inbound_router)
router.include_router(extraction_router)
router.include_router(telegram_router)
router.include_router(documents_router)
router.include_router(notifications_router)
router.include_router(search_router)
router.include_router(invoicing_router)
router.include_router(compliance_router)
router.include_router(radar_router)
router.include_router(next_load_router)
router.include_router(assistant_router)
router.include_router(public_api_router)
router.include_router(audit_router)

