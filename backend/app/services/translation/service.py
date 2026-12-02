"""Bilingual Translation Service with Freight Entity Preservation (Step 07).

Translates driver communications between uz/ru and en while strictly preserving:
- Invariant freight terms (BOL, POD, Rate Con, Lumper, Detention)
- Critical factual entities (appointment times, dollar rates, weights, phone numbers)
Always marks output as machine-generated to enforce human verification.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from app.services.translation.glossary import (
    INVARIANT_TERMS,
    RU_TO_EN_GLOSSARY,
    UZ_TO_EN_GLOSSARY,
)

# Regex to detect critical figures (times, weights, currency, phone numbers)
CRITICAL_ENTITY_REGEXES = {
    "time": re.compile(r"\b([01]?\d|2[0-3]):[0-5]\d\b"),
    "currency": re.compile(r"\$\s*\d+(?:,\d{3})*(?:\.\d{2})?"),
    "weight_lbs": re.compile(r"\b\d{1,3}(?:,\d{3})*\s*(?:lbs?|pound|фунт|кг|kg)\b", re.IGNORECASE),
    "phone": re.compile(r"\b(?:\+?1[-.\s]?)?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}\b"),
}


@dataclass(frozen=True)
class TranslationResult:
    original_text: str
    translated_text: str
    source_language: str
    target_language: str
    is_machine_translation: bool
    critical_entities: list[dict[str, str]]
    preserved_terms: list[str]


class TranslationService:
    """Translates freight messages with glossary preservation and entity extraction."""

    def detect_language(self, text: str) -> str:
        """Determines if text is primarily Cyrillic (ru), Uzbek Latin (uz), or English (en)."""
        clean = text.strip()
        if not clean:
            return "en"

        cyrillic_chars = len(re.findall(r"[\u0400-\u04FF]", clean))
        if cyrillic_chars > len(clean) * 0.2:
            return "ru"

        # Use Uzbek-specific Latin diacritics and whole-word freight/function tokens
        # so English words like "yet", "bold", "damage" are never misclassified as Uzbek.
        lower = clean.lower()
        if re.search(r"\b\w*(?:o'|g'|oʻ|gʻ)\w*\b", lower):
            return "uz"
        uz_word_pattern = re.compile(
            r"\b(?:yuk|manzil|kerak|tirbandlik|qildim|qilyapman|yetdim|yetkazib|bo'ldi|dam\s+olish|haydovchi|jo'nat)\b"
        )
        if uz_word_pattern.search(lower):
            return "uz"

        return "en"

    def extract_critical_entities(self, text: str) -> list[dict[str, str]]:
        """Extracts numerical, temporal, and financial facts from text."""
        entities: list[dict[str, str]] = []
        for kind, pattern in CRITICAL_ENTITY_REGEXES.items():
            for match in pattern.finditer(text):
                entities.append({"type": kind, "value": match.group(0)})
        return entities

    def translate(
        self,
        text: str,
        target_language: str = "en",
        source_language: str | None = None,
    ) -> TranslationResult:
        clean = text.strip()
        source_lang = source_language or self.detect_language(clean)

        critical_entities = self.extract_critical_entities(clean)

        # Track preserved invariant freight terms
        preserved: list[str] = []
        for term in INVARIANT_TERMS:
            if re.search(rf"\b{re.escape(term)}\b", clean, re.IGNORECASE):
                preserved.append(term)

        # Domain glossary translation
        translated = clean
        if source_lang == "uz" and target_language == "en":
            for phrase, eng in UZ_TO_EN_GLOSSARY.items():
                pattern = re.compile(rf"\b{re.escape(phrase)}\b", re.IGNORECASE)
                translated = pattern.sub(eng, translated)
        elif source_lang == "ru" and target_language == "en":
            for phrase, eng in RU_TO_EN_GLOSSARY.items():
                pattern = re.compile(rf"\b{re.escape(phrase)}\b", re.IGNORECASE)
                translated = pattern.sub(eng, translated)

        # If same language or no match, translated equals cleaned text
        return TranslationResult(
            original_text=clean,
            translated_text=translated,
            source_language=source_lang,
            target_language=target_language,
            is_machine_translation=True,
            critical_entities=critical_entities,
            preserved_terms=preserved,
        )
