"""Pre-extraction content sanitizer.

Strips invisible characters, bidi overrides, control characters,
and enforces prompt injection boundary demarcation.
"""

from __future__ import annotations

import re

# Invisible, zero-width, and RTL control characters
INVISIBLE_CHARS_PATTERN = re.compile(
    r"[\u200b\u200c\u200d\ufeff\u202a-\u202e\u2066-\u2069]"
)

# ASCII control characters excluding newline, carriage return, and tab
CONTROL_CHARS_PATTERN = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f]")

# Delimiter tags used to strictly quarantine untrusted freight content
DELIMITER_START = "<untrusted_freight_content>"
DELIMITER_END = "</untrusted_freight_content>"


def sanitize_raw_input(text: str) -> str:
    """Sanitizes raw input text by stripping invisible and malicious control characters."""
    if not text:
        return ""

    # 1. Strip invisible and zero-width characters
    cleaned = INVISIBLE_CHARS_PATTERN.sub("", text)

    # 2. Strip dangerous control characters
    cleaned = CONTROL_CHARS_PATTERN.sub("", cleaned)

    # 3. Neutralize literal boundary escape tags inside the payload to prevent breakout
    cleaned = cleaned.replace("</untrusted_freight_content>", "[ESCAPED_BOUNDARY]")
    cleaned = cleaned.replace("<untrusted_freight_content>", "[ESCAPED_BOUNDARY]")

    return cleaned.strip()


def wrap_untrusted_content(sanitized_text: str) -> str:
    """Wraps untrusted freight content inside rigid delimiters for LLM isolation."""
    return f"{DELIMITER_START}\n{sanitized_text}\n{DELIMITER_END}"
