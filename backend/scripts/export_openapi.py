"""Export OpenAPI schema to JSON for frontend TypeScript client generation."""

from __future__ import annotations

import json
from pathlib import Path

from app.main import app


def export_openapi() -> None:
    schema = app.openapi()
    out_dir = Path(__file__).resolve().parent.parent / "dist"
    out_dir.mkdir(exist_ok=True)
    out_file = out_dir / "openapi.json"
    out_file.write_text(json.dumps(schema, indent=2), encoding="utf-8")
    print(f"[YOLBARS] OpenAPI schema exported successfully to {out_file}")


if __name__ == "__main__":
    export_openapi()
