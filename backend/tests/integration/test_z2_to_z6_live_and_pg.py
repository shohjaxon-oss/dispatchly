"""Live & PostgreSQL integration tests covering Z2 (OCR), Z3 (LLM/no-defaults), Z4 (EIA/FMCSA), Z5 (translation/Telegram), and Z6 (PG search)."""

from __future__ import annotations

import os
import shutil
import uuid

import httpx
import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.core.config import get_settings
from app.db.session import set_rls_org_id
from app.integrations.fmcsa.client import OfficialFMCSAClient
from app.services.extraction.extractor import ExtractionService
from app.services.extraction.llm_client import LlmExtractionClient
from app.services.fuel.service import FuelPriceService
from app.services.invoicing.pdf_builder import build_text_pdf
from app.services.ocr_service import OcrProcessingError, TesseractOcrDriver
from app.services.search_service import SearchService
from app.services.translation.service import TranslationService

APP_PG_URL = os.getenv(
    "YOLBARS_APP_TEST_DATABASE_URL",
    "postgresql+asyncpg://yolbars_app:yolbars_pass@127.0.0.1:5433/yolbars",
)
OWNER_PG_URL = os.getenv(
    "YOLBARS_DATABASE_URL",
    "postgresql+asyncpg://yolbars_owner:owner_password_change_in_prod@127.0.0.1:5433/yolbars",
)


def test_z2_real_tesseract_ocr_on_pdf_and_fail_closed() -> None:
    """Verify TesseractOcrDriver extracts real text from rasterized PDF and fails closed on garbage."""
    if shutil.which("tesseract") is None or shutil.which("pdftoppm") is None:
        pytest.skip("tesseract/pdftoppm not installed in this environment")

    driver = TesseractOcrDriver()
    pdf_bytes = build_text_pdf(
        [
            (14, "RATE CONFIRMATION 8821"),
            (12, "Broker: Apex Freight LLC"),
            (12, "Origin: Chicago IL"),
            (12, "Destination: Dallas TX"),
            (12, "Rate: $2450.00"),
        ],
        title="RATE CONFIRMATION 8821",
    )
    extracted, conf = driver.extract_text_and_confidence(pdf_bytes, "application/pdf")
    assert "RATE CONFIRMATION" in extracted.upper() or "CHICAGO" in extracted.upper()
    assert 0.0 < conf <= 1.0

    with pytest.raises(OcrProcessingError):
        driver.extract_text_and_confidence(b"not-a-pdf-or-image", "image/png")


@pytest.mark.asyncio
async def test_z3_no_fabricated_length_ft_and_unconfigured_llm_returns_none() -> None:
    """Verify dry van without explicit length leaves length_ft=None and unconfigured LLM returns None."""
    svc = ExtractionService(llm_client=LlmExtractionClient(api_key=""))
    res = await svc.extract_async("Load Offer: Chicago, IL to Dallas, TX dry van $2500")
    assert res["extracted_data"]["equipment"] == "dry_van"
    assert res["extracted_data"]["length_ft"] is None
    assert res["extraction_provider"] == "deterministic_fallback"


def test_z4_live_eia_fuel_price_and_fail_closed() -> None:
    """Verify FuelPriceService fetches live EIA diesel price when key is set, and fails closed without key."""
    no_key = FuelPriceService(api_key="")
    unavail = no_key.get_current_fuel_price()
    assert unavail.price_per_gallon is None
    assert unavail.source == "unavailable"

    settings = get_settings()
    if not settings.eia_api_key:
        pytest.skip("YOLBARS_EIA_API_KEY not configured")

    live = FuelPriceService(api_key=settings.eia_api_key).get_current_fuel_price()
    assert live.price_per_gallon is not None
    assert 1.5 <= live.price_per_gallon <= 10.0
    assert live.source == "us_eia_open_data"
    assert len(live.effective_date) >= 4


@pytest.mark.asyncio
async def test_z4_live_fmcsa_dot_socrata_lookup() -> None:
    """Verify OfficialFMCSAClient queries live DOT Socrata Open Data for USDOT 429755."""
    client = OfficialFMCSAClient(web_key="")
    rec = await client.get_by_dot("429755")
    assert rec is not None
    assert "GAS COMPRESSION" in rec.legal_name.upper()
    assert rec.source == "fmcsa_dot_socrata"


@pytest.mark.asyncio
async def test_z5_telegram_bot_token_live_get_me() -> None:
    """Verify configured Telegram bot token responds cleanly to getMe."""
    token = get_settings().telegram_bot_token
    if not token:
        pytest.skip("YOLBARS_TELEGRAM_BOT_TOKEN not configured")

    async with httpx.AsyncClient(timeout=8.0) as client:
        resp = await client.get(f"https://api.telegram.org/bot{token}/getMe")
        assert resp.status_code == 200
        data = resp.json()
        assert data.get("ok") is True
        assert data["result"]["is_bot"] is True


def test_z5_translation_language_detection_accuracy() -> None:
    """Verify English words 'yet'/'bold'/'damage' are never misclassified as Uzbek."""
    svc = TranslationService()
    assert svc.detect_language("The truck is not yet ready and has bold damage.") == "en"
    assert svc.detect_language("Yuk manzilga yetdi, haydovchi dam olish kerak.") == "uz"
    assert svc.detect_language("Груз доставлен на склад вовремя.") == "ru"


@pytest.mark.asyncio
async def test_z6_postgres_search_service_with_rls() -> None:
    """Verify SearchService runs cleanly against real PostgreSQL 16 under non-superuser RLS."""
    owner_engine = create_async_engine(OWNER_PG_URL, echo=False)
    app_engine = create_async_engine(APP_PG_URL, echo=False)
    owner_maker = async_sessionmaker(owner_engine, class_=AsyncSession, expire_on_commit=False)
    app_maker = async_sessionmaker(app_engine, class_=AsyncSession, expire_on_commit=False)

    org_id = uuid.uuid4()
    broker_id = uuid.uuid4()
    try:
        async with owner_maker() as s:
            await s.execute(
                text(
                    "INSERT INTO organization (id, name, slug, plan, is_active) "
                    "VALUES (:id, :name, :slug, 'pro', true)"
                ),
                {"id": org_id, "name": "Search Org", "slug": f"srch-{org_id.hex[:8]}"},
            )
            await s.commit()

        async with app_maker() as s:
            await set_rls_org_id(s, org_id)
            await s.execute(
                text(
                    "INSERT INTO broker (id, organization_id, name, mc_number, verification_status, version) "
                    "VALUES (:id, :org_id, 'Apex Horizon Logistics', '774411', 'verified', 1)"
                ),
                {"id": broker_id, "org_id": org_id},
            )
            await s.commit()

        async with app_maker() as s:
            await set_rls_org_id(s, org_id)
            svc = SearchService(s, org_id, user_role="admin")
            resp = await svc.search("Apex Horizon", entity_types=["brokers"])
            assert resp.total_matches >= 1
            assert resp.groups["brokers"][0].title == "Apex Horizon Logistics"
    finally:
        async with owner_maker() as s:
            await s.execute(text("DELETE FROM broker WHERE organization_id = :o"), {"o": org_id})
            await s.execute(text("DELETE FROM organization WHERE id = :o"), {"o": org_id})
            await s.commit()
        await owner_engine.dispose()
        await app_engine.dispose()
