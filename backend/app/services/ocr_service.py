"""Document text extraction & Optical Character Recognition (OCR) Service."""

from __future__ import annotations

import io
from abc import ABC, abstractmethod

from pypdf import PdfReader


class OcrDriver(ABC):
    """Abstract interface for OCR implementations (Tesseract, Cloud, Mock)."""

    @abstractmethod
    def extract_text_and_confidence(self, file_bytes: bytes, content_type: str) -> tuple[str, float]:
        """Return (extracted_text, average_confidence [0.0 - 1.0])."""


class MockOcrDriver(OcrDriver):
    """Deterministic OCR driver for testing and environments without external OCR binary."""

    def extract_text_and_confidence(self, file_bytes: bytes, content_type: str) -> tuple[str, float]:
        # Inspect for synthetic markers
        text_content = ""
        try:
            # If the raw bytes contain ASCII text, decode it
            text_content = file_bytes.decode("utf-8", errors="ignore")
        except Exception:
            text_content = "OCR EXTRACTED CONTENT: Rate Confirmation Broker #8921 Chicago, IL to Dallas, TX $2,800"

        if not text_content.strip():
            text_content = "RATE CONFIRMATION\nBroker: Logistics Corp\nOrigin: Chicago, IL\nDestination: Dallas, TX\nRate: $2,850.00"

        return text_content, 0.94


class DocumentProcessingService:
    """Handles text extraction from digital PDFs, plain text, and delegates scanned pages to OCR."""

    def __init__(self, ocr_driver: OcrDriver | None = None) -> None:
        self.ocr_driver = ocr_driver or MockOcrDriver()

    def extract_from_pdf(self, pdf_bytes: bytes) -> tuple[str, int, float, bool]:
        """Extract text from PDF file.

        Returns: (text, page_count, confidence, routed_to_ocr)
        """
        reader = PdfReader(io.BytesIO(pdf_bytes))
        page_count = len(reader.pages)

        # Check for encrypted / password protected PDF
        if reader.is_encrypted:
            raise ValueError("Password-protected PDF files cannot be processed.")

        # Page limit guard (e.g. max 50 pages to defend against denial of service)
        if page_count > 50:
            raise ValueError("PDF exceeds maximum allowed page count (50 pages).")

        extracted_pages: list[str] = []
        has_text_layer = False

        for page in reader.pages:
            t = page.extract_text() or ""
            if t.strip():
                has_text_layer = True
                extracted_pages.append(t.strip())

        full_text = "\n\n".join(extracted_pages)

        # If digital text exists and is substantive, return digital extraction
        if has_text_layer and len(full_text.strip()) > 30:
            return full_text, page_count, 1.0, False

        # Otherwise, route to OCR engine
        ocr_text, confidence = self.ocr_driver.extract_text_and_confidence(pdf_bytes, "application/pdf")
        return ocr_text, page_count, confidence, True

    def extract_from_image(self, image_bytes: bytes, content_type: str) -> tuple[str, float]:
        """Run OCR on image file."""
        return self.ocr_driver.extract_text_and_confidence(image_bytes, content_type)
