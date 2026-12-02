"""Z0 No-Fakes Guard — fails when production paths default to mock/stub drivers or fabricated provenance."""

from __future__ import annotations

import pathlib
import re
import sys

APP_DIR = pathlib.Path("backend/app")

ALWAYS_FORBIDDEN: list[tuple[str, re.Pattern[str], str]] = [
    (
        "DEFAULT_MOCK_CLIENT",
        re.compile(r"(MockOcrDriver|MockFMCSAClient\(\)|Fixture\w+\(\))"),
        "Production code path defaults to a Mock/Fixture driver or client.",
    ),
    (
        "HARDCODED_FUEL_BENCHMARK",
        re.compile(r"OFFICIAL_BENCHMARK_PRICE\s*="),
        "Hard-coded fuel benchmark constant.",
    ),
]

REQUIRES_HTTPX: list[tuple[str, re.Pattern[str], str]] = [
    (
        "UNBACKED_EIA_PROVENANCE",
        re.compile(r"us_eia_open_data"),
        "EIA provenance label used in file without an httpx network call.",
    ),
    (
        "UNBACKED_OSRM_PROVENANCE",
        re.compile(r"osrm_highway"),
        "OSRM provenance label used in file without an httpx network call.",
    ),
]


def main() -> int:
    findings: list[str] = []
    for path in sorted(APP_DIR.rglob("*.py")):
        rel = path.as_posix()
        text = path.read_text(encoding="utf-8")
        has_network_call = "httpx." in text
        for idx, line in enumerate(text.splitlines(), start=1):
            for code, pattern, desc in ALWAYS_FORBIDDEN:
                if pattern.search(line):
                    findings.append(f"[{code}] {rel}:{idx} — {desc} ({line.strip()})")
            if not has_network_call:
                for code, pattern, desc in REQUIRES_HTTPX:
                    if pattern.search(line):
                        findings.append(f"[{code}] {rel}:{idx} — {desc} ({line.strip()})")

    if findings:
        print("NO-FAKES GUARD FINDINGS:")
        for item in findings:
            print(f"  - {item}")
        print(f"\nFAIL: {len(findings)} fake/stub default(s) remain in production paths.")
        return 1

    print("PASS: 0 mock/fake defaults or unbacked provenance labels found in backend/app/.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
