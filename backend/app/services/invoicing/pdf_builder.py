"""Deterministic pure-Python PDF & Factoring Packet Builder (Step 08.3).

Uses standard PDF 1.4 object generation (zero non-permissive dependencies)
plus permissive BSD-3-Clause `pypdf` for merging confirmed attachments into a
single factoring packet PDF, or standard `zipfile` for ZIP packets.
"""

from __future__ import annotations

import hashlib
import io
import zipfile
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from typing import Literal

from pypdf import PdfReader, PdfWriter

LOCALE_LABELS: dict[str, dict[str, str]] = {
    "en": {
        "invoice_title": "FREIGHT INVOICE",
        "invoice_number": "Invoice #",
        "issued": "Issued",
        "due": "Due Date",
        "terms": "Terms",
        "bill_to": "Bill To (Broker)",
        "carrier": "Carrier / Remit To",
        "load_ref": "Load Reference",
        "description": "Description",
        "qty": "Qty",
        "rate": "Rate",
        "amount": "Amount",
        "subtotal": "Subtotal",
        "paid": "Amount Paid",
        "balance": "Balance Due",
        "tax_note": "Tax handling is out of scope and remains per-tenant responsibility.",
        "packet_cover": "FACTORING SUBMISSION PACKET",
    },
    "uz": {
        "invoice_title": "YUK TASHISH HISOB-FAKTURASI",
        "invoice_number": "Hisob-faktura #",
        "issued": "Berilgan sana",
        "due": "To'lov muddati",
        "terms": "Shartlar",
        "bill_to": "To'lovchi (Broker)",
        "carrier": "Tashuvchi",
        "load_ref": "Yuk raqami",
        "description": "Tavsif",
        "qty": "Miqdor",
        "rate": "Narx",
        "amount": "Summa",
        "subtotal": "Jami",
        "paid": "To'langan",
        "balance": "Qoldiq",
        "tax_note": "Soliq hisobi tizim doirasidan tashqarida va tenant mas'uliyatidir.",
        "packet_cover": "FAKTORING HUJJATLAR PAKETI",
    },
    "ru": {
        "invoice_title": "СЧЕТ НА ПЕРЕВОЗКУ ГРУЗА",
        "invoice_number": "Счет №",
        "issued": "Дата выставления",
        "due": "Срок оплаты",
        "terms": "Условия",
        "bill_to": "Плательщик (Брокер)",
        "carrier": "Перевозчик",
        "load_ref": "Номер груза",
        "description": "Описание",
        "qty": "Кол-во",
        "rate": "Тариф",
        "amount": "Сумма",
        "subtotal": "Итого",
        "paid": "Оплачено",
        "balance": "К оплате",
        "tax_note": "Налоговый учет находится вне рамок сервиса и является ответственностью арендатора.",
        "packet_cover": "ПАКЕТ ДОКУМЕНТОВ ДЛЯ ФАКТОРИНГА",
    },
}


def _pdf_escape(text: str) -> str:
    """Escape parentheses and non-ASCII safely for standard PDF Type1 Helvetica streams."""
    ascii_safe = text.encode("latin-1", errors="replace").decode("latin-1")
    return ascii_safe.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def build_text_pdf(lines: list[tuple[int, str]], title: str = "Document") -> bytes:
    """Build a deterministic, valid single/multi-page PDF 1.4 document from styled text lines.

    Each entry in `lines` is `(font_size, text)`.
    """
    page_height = 792
    margin_top = 748
    margin_bottom = 48
    pages_ops: list[list[str]] = [[]]
    y = margin_top

    for font_size, raw_text in lines:
        line_height = max(12, int(font_size * 1.4))
        if y - line_height < margin_bottom:
            pages_ops.append([])
            y = margin_top

        escaped = _pdf_escape(raw_text)
        font_name = "/F2" if font_size >= 12 else "/F1"
        pages_ops[-1].append(
            f"BT {font_name} {font_size} Tf 48 {y} Td ({escaped}) Tj ET"
        )
        y -= line_height

    # Assemble deterministic PDF objects
    objects: list[bytes] = []

    def add_obj(body: str | bytes) -> int:
        raw = body.encode("latin-1") if isinstance(body, str) else body
        objects.append(raw)
        return len(objects)

    # 1: Catalog, 2: Pages placeholder
    catalog_id = add_obj("")
    pages_id = add_obj("")
    font1_id = add_obj(
        "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"
    )
    font2_id = add_obj(
        "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold >>"
    )

    page_ids: list[int] = []
    for ops in pages_ops:
        stream_str = "\n".join(ops) + "\n"
        stream_bytes = stream_str.encode("latin-1")
        content_id = add_obj(
            f"<< /Length {len(stream_bytes)} >>\nstream\n".encode("latin-1")
            + stream_bytes
            + b"endstream"
        )
        page_id = add_obj(
            f"<< /Type /Page /Parent {pages_id} 0 R "
            f"/MediaBox [0 0 612 {page_height}] "
            f"/Resources << /Font << /F1 {font1_id} 0 R /F2 {font2_id} 0 R >> >> "
            f"/Contents {content_id} 0 R >>"
        )
        page_ids.append(page_id)

    kids = " ".join(f"{pid} 0 R" for pid in page_ids)
    objects[catalog_id - 1] = (
        f"<< /Type /Catalog /Pages {pages_id} 0 R >>"
    ).encode("latin-1")
    objects[pages_id - 1] = (
        f"<< /Type /Pages /Kids [{kids}] /Count {len(page_ids)} >>"
    ).encode("latin-1")

    buf = io.BytesIO()
    buf.write(b"%PDF-1.4\n")
    offsets: list[int] = []
    for idx, obj_bytes in enumerate(objects, start=1):
        offsets.append(buf.tell())
        buf.write(f"{idx} 0 obj\n".encode("latin-1"))
        buf.write(obj_bytes)
        buf.write(b"\nendobj\n")

    xref_pos = buf.tell()
    buf.write(f"xref\n0 {len(objects) + 1}\n".encode("latin-1"))
    buf.write(b"0000000000 65535 f \n")
    for off in offsets:
        buf.write(f"{off:010d} 00000 n \n".encode("latin-1"))

    buf.write(
        (
            f"trailer\n<< /Size {len(objects) + 1} /Root {catalog_id} 0 R >>\n"
            f"startxref\n{xref_pos}\n%%EOF\n"
        ).encode("latin-1")
    )
    return buf.getvalue()


@dataclass
class InvoicePdfInput:
    tenant_name: str
    carrier_name: str
    carrier_mc: str | None
    broker_name: str
    broker_mc: str | None
    invoice_number: str
    issued_at: datetime
    due_date: datetime | None
    payment_terms: str
    currency: str
    load_reference: str
    lines: list[tuple[str, Decimal, Decimal, Decimal]]  # (desc, qty, rate, amount)
    subtotal_usd: Decimal
    total_usd: Decimal
    amount_paid_usd: Decimal
    notes: str | None = None
    locale: Literal["en", "uz", "ru"] = "en"


def render_invoice_pdf(data: InvoicePdfInput) -> bytes:
    """Render a deterministic invoice PDF with tenant branding and tax disclaimer."""
    lbl = LOCALE_LABELS.get(data.locale, LOCALE_LABELS["en"])
    balance = max(Decimal("0.00"), data.total_usd - data.amount_paid_usd)

    lines: list[tuple[int, str]] = [
        (16, f"{data.tenant_name} — {lbl['invoice_title']}"),
        (10, f"{lbl['invoice_number']}: {data.invoice_number}"),
        (10, f"{lbl['issued']}: {data.issued_at.strftime('%Y-%m-%d')}"),
        (
            10,
            f"{lbl['due']}: {data.due_date.strftime('%Y-%m-%d') if data.due_date else 'Upon Receipt'}",
        ),
        (10, f"{lbl['terms']}: {data.payment_terms} ({data.currency})"),
        (10, "-" * 72),
        (11, f"{lbl['carrier']}: {data.carrier_name} ({data.carrier_mc or 'N/A'})"),
        (11, f"{lbl['bill_to']}: {data.broker_name} ({data.broker_mc or 'N/A'})"),
        (10, f"{lbl['load_ref']}: {data.load_reference}"),
        (10, "-" * 72),
        (11, f"{lbl['description']} | {lbl['qty']} | {lbl['rate']} | {lbl['amount']}"),
    ]

    for desc, qty, rate, amt in data.lines:
        lines.append(
            (10, f"{desc[:36]} | {qty:.2f} | ${rate:,.2f} | ${amt:,.2f}")
        )

    lines.extend(
        [
            (10, "-" * 72),
            (11, f"{lbl['subtotal']}: ${data.subtotal_usd:,.2f} {data.currency}"),
            (10, f"{lbl['paid']}: ${data.amount_paid_usd:,.2f} {data.currency}"),
            (13, f"{lbl['balance']}: ${balance:,.2f} {data.currency}"),
        ]
    )

    if data.notes:
        lines.append((9, f"Notes: {data.notes[:120]}"))

    lines.append((8, lbl["tax_note"]))
    return build_text_pdf(lines, title=data.invoice_number)


def build_factoring_packet(
    *,
    invoice_pdf: bytes,
    invoice_number: str,
    attachments: list[tuple[str, str, bytes]],  # (doc_type, filename, raw_bytes)
    packet_format: Literal["pdf", "zip"] = "pdf",
) -> tuple[bytes, str]:
    """Assemble invoice + rate confirmation + BOL/POD into a single PDF or ZIP.

    Returns `(packet_bytes, sha256_hex)`.
    """
    if packet_format == "zip":
        zbuf = io.BytesIO()
        with zipfile.ZipFile(zbuf, mode="w", compression=zipfile.ZIP_DEFLATED) as zf:
            zf.writestr(f"00_{invoice_number}.pdf", invoice_pdf)
            for idx, (doc_type, filename, raw) in enumerate(attachments, start=1):
                safe_name = filename.replace("/", "_").replace("\\", "_")
                zf.writestr(f"{idx:02d}_{doc_type}_{safe_name}", raw)
        packet_bytes = zbuf.getvalue()
        return packet_bytes, hashlib.sha256(packet_bytes).hexdigest()

    writer = PdfWriter()
    inv_reader = PdfReader(io.BytesIO(invoice_pdf))
    for page in inv_reader.pages:
        writer.add_page(page)

    for doc_type, filename, raw in attachments:
        try:
            if raw.lstrip().startswith(b"%PDF"):
                reader = PdfReader(io.BytesIO(raw))
                for page in reader.pages:
                    writer.add_page(page)
            else:
                # Non-PDF attachment (e.g. PNG/JPG photo of BOL/POD): include indexed receipt page
                stub_pdf = build_text_pdf(
                    [
                        (14, f"ATTACHED DOCUMENT: {doc_type.upper()}"),
                        (11, f"Filename: {filename}"),
                        (10, f"Size: {len(raw)} bytes"),
                        (10, f"SHA-256: {hashlib.sha256(raw).hexdigest()}"),
                    ],
                    title=filename,
                )
                stub_reader = PdfReader(io.BytesIO(stub_pdf))
                for page in stub_reader.pages:
                    writer.add_page(page)
        except Exception:
            fallback_pdf = build_text_pdf(
                [
                    (14, f"ATTACHED DOCUMENT (BINARY): {doc_type.upper()}"),
                    (11, f"Filename: {filename}"),
                    (10, f"SHA-256: {hashlib.sha256(raw).hexdigest()}"),
                ]
            )
            fallback_reader = PdfReader(io.BytesIO(fallback_pdf))
            for page in fallback_reader.pages:
                writer.add_page(page)

    out = io.BytesIO()
    writer.write(out)
    packet_bytes = out.getvalue()
    return packet_bytes, hashlib.sha256(packet_bytes).hexdigest()
