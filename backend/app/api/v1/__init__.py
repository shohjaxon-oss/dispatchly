"""v1 API router — aggregates all sub-routers."""

from __future__ import annotations

from fastapi import APIRouter

from app.api.v1.auth import router as auth_router
from app.api.v1.brokers import router as brokers_router
from app.api.v1.carriers import router as carriers_router
from app.api.v1.dashboard import router as dashboard_router
from app.api.v1.drivers import router as drivers_router
from app.api.v1.equipment import router as equipment_router
from app.api.v1.health import router as health_router
from app.api.v1.loads import router as loads_router

router = APIRouter()
router.include_router(health_router)
router.include_router(auth_router)
router.include_router(carriers_router)
router.include_router(drivers_router)
router.include_router(equipment_router)
router.include_router(brokers_router)
router.include_router(loads_router)
router.include_router(dashboard_router)
