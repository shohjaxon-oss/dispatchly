"""Document text extraction & Optical Character Recognition (OCR) Service."""

from __future__ import annotations

import csv
import io
import os
import shutil
import subprocess  # noqa: S404
import tempfile
from abc import ABC, abstractmethod
from pathlib import Path

from pypdf import PdfReader

from app.core.config import get_settings


class OcrProcessingError(RuntimeError):
    """Raised when OCR fails or cannot extract readable text (fail-closed)."""


class OcrDriver(ABC):
    """Abstract interface for OCR implementations (Tesseract, Cloud)."""

    @abstractmethod
    def extract_text_and_confidence(self, file_bytes: bytes, content_type: str) -> tuple[str, float]:
        """Return (extracted_text, average_confidence [0.0 - 1.0])."""


class TesseractOcrDriver(OcrDriver):
    """Real Tesseract OCR driver using TSV confidence scoring (never fabricates text)."""

    def __init__(self, tesseract_cmd: str | None = None, pdftoppm_cmd: str | None = None) -> None:
        settings = get_settings()
        self.tesseract_cmd = tesseract_cmd or settings.tesseract_cmd
        self.pdftoppm_cmd = pdftoppm_cmd or settings.pdftoppm_cmd

    def _run_tesseract_on_image(self, image_path: Path) -> tuple[str, float]:
        cmd = [
            self.tesseract_cmd,
            str(image_path),
            "stdout",
            "--psm",
            "6",
            "tsv",
        ]
        try:
            proc = subprocess.run(  # noqa: S603
                cmd,
                capture_output=True,
                text=True,
                timeout=30,
                check=False,
            )
        except FileNotFoundError as exc:
            raise OcrProcessingError(f"Tesseract binary not found: {self.tesseract_cmd}") from exc
        except subprocess.TimeoutExpired as exc:
            raise OcrProcessingError("Tesseract OCR timed out.") from exc

        if proc.returncode != 0:
            err = (proc.stderr or "").strip() or f"exit code {proc.returncode}"
            raise OcrProcessingError(f"Tesseract OCR failed: {err}")

        words: list[str] = []
        confidences: list[float] = []
        reader = csv.DictReader(io.StringIO(proc.stdout), delimiter="\t")
        for row in reader:
            txt = (row.get("text") or "").strip()
            conf_raw = row.get("conf") or "-1"
            try:
                conf = float(conf_raw)
            except ValueError:
                conf = -1.0
            if txt and conf >= 0.0:
                words.append(txt)
                confidences.append(conf / 100.0)

        text = " ".join(words).strip()
        if not text:
            raise OcrProcessingError("OCR extracted no readable text.")
        mean_conf = sum(confidences) / len(confidences) if confidences else 0.0
        return text, round(max(0.0, min(1.0, mean_conf)), 4)

    def extract_text_and_confidence(self, file_bytes: bytes, content_type: str) -> tuple[str, float]:
        if not file_bytes:
            raise OcrProcessingError("Empty file provided for OCR.")
        if shutil.which(self.tesseract_cmd) is None and not Path(self.tesseract_cmd).exists():
            raise OcrProcessingError(f"Tesseract binary not installed: {self.tesseract_cmd}")

        with tempfile.TemporaryDirectory(prefix="dispatchly_ocr_") as tmp_dir:
            tmp_path = Path(tmp_dir)
            if content_type == "application/pdf":
                if shutil.which(self.pdftoppm_cmd) is None and not Path(self.pdftoppm_cmd).exists():
                    raise OcrProcessingError(f"pdftoppm binary not installed: {self.pdftoppm_cmd}")
                pdf_path = tmp_path / "input.pdf"
                pdf_path.write_bytes(file_bytes)
                prefix = tmp_path / "page"
                proc = subprocess.run(  # noqa: S603
                    [self.pdftoppm_cmd, "-png", "-r", "200", str(pdf_path), str(prefix)],
                    capture_output=True,
                    text=True,
                    timeout=30,
                    check=False,
                )
                if proc.returncode != 0:
                    raise OcrProcessingError(f"PDF rasterization failed: {(proc.stderr or '').strip()}")
                page_images = sorted(tmp_path.glob("page-*.png"))
                if not page_images:
                    raise OcrProcessingError("No pages produced during PDF rasterization.")
                texts: list[str] = []
                confs: list[float] = []
                for img in page_images[:50]:
                    page_text, page_conf = self._run_tesseract_on_image(img)
                    texts.append(page_text)
                    confs.append(page_conf)
                return "\n\n".join(texts), round(sum(confs) / len(confs), 4)

            ext = ".png"
            if "jpeg" in content_type or "jpg" in content_type:
                ext = ".jpg"
            elif "tiff" in content_type:
                ext = ".tiff"
            img_path = tmp_path / f"input{ext}"
            img_path.write_bytes(file_bytes)
            os.chmod(img_path, 0o600)
            return self._run_tesseract_on_image(img_path)


class DocumentProcessingService:
    """Handles text extraction from digital PDFs and delegates scanned pages/images to Tesseract OCR."""

    def __init__(self, ocr_driver: OcrDriver | None = None) -> None:
        self.ocr_driver = ocr_driver or TesseractOcrDriver()

    def extract_from_pdf(self, pdf_bytes: bytes) -> tuple[str, int, float, bool]:
        """Extract text from PDF file.

        Returns: (text, page_count, confidence, routed_to_ocr)
        """
        reader = PdfReader(io.BytesIO(pdf_bytes))
        page_count = len(reader.pages)

        if reader.is_encrypted:
            raise ValueError("Password-protected PDF files cannot be processed.")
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
        if has_text_layer and len(full_text.strip()) > 30:
            return full_text, page_count, 1.0, False

        ocr_text, confidence = self.ocr_driver.extract_text_and_confidence(pdf_bytes, "application/pdf")
        return ocr_text, page_count, confidence, True

    def extract_from_image(self, image_bytes: bytes, content_type: str) -> tuple[str, float]:
        """Run real OCR on image file."""
        return self.ocr_driver.extract_text_and_confidence(image_bytes, content_type)
