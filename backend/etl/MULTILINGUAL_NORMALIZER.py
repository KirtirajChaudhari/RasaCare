"""
Multilingual name normalization for canonical entity resolution.

Supports: English, Sanskrit (IAST), Hindi, Marathi (via Devanagari→IAST),
Scientific Latin (binomial).

All outputs are lowercase ASCII strings safe for alias registry keys.
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field
from typing import Final


# ---------------------------------------------------------------------------
# Controlled vocabulary normalization tables
# ---------------------------------------------------------------------------

DOSHA_VARIANTS: Final[dict[str, str]] = {
    "vata": "vata", "vaata": "vata", "vāta": "vata", "वात": "vata",
    "pitta": "pitta", "pita": "pitta", "pittā": "pitta", "पित्त": "pitta",
    "kapha": "kapha", "kafa": "kapha", "कफ": "kapha",
}

RASA_VARIANTS: Final[dict[str, str]] = {
    "madhura": "madhura", "sweet": "madhura", "madhur": "madhura", "मधुर": "madhura",
    "amla": "amla", "sour": "amla", "aml": "amla", "अम्ल": "amla",
    "lavana": "lavana", "salty": "lavana", "salt": "lavana", "lavan": "lavana", "लवण": "lavana",
    "katu": "katu", "pungent": "katu", "कटु": "katu",
    "tikta": "tikta", "bitter": "tikta", "tikt": "tikta", "तिक्त": "tikta",
    "kashaya": "kashaya", "astringent": "kashaya", "kashay": "kashaya", "कषाय": "kashaya",
}

VIRYA_VARIANTS: Final[dict[str, str]] = {
    "ushna": "ushna", "hot": "ushna", "heating": "ushna",
    "ushṇa": "ushna", "उष्ण": "ushna",
    "sheeta": "sheeta", "shita": "sheeta", "cool": "sheeta", "cooling": "sheeta",
    "cold": "sheeta", "śīta": "sheeta", "shital": "sheeta", "शीत": "sheeta",
}

VIPAKA_VARIANTS: Final[dict[str, str]] = {
    # madhura and amla reuse RASA_VARIANTS; katu reuses; just handle aliases
    "madhura vipaka": "madhura", "sweet vipaka": "madhura",
    "amla vipaka": "amla", "sour vipaka": "amla",
    "katu vipaka": "katu", "pungent vipaka": "katu",
}

GUNA_VARIANTS: Final[dict[str, str]] = {
    "guru": "guru", "heavy": "guru",
    "laghu": "laghu", "light": "laghu",
    "snigdha": "snigdha", "unctuous": "snigdha", "oily": "snigdha", "oleaginous": "snigdha",
    "ruksha": "ruksha", "dry": "ruksha", "rough": "ruksha",
    "ushna": "ushna",  # guna context
    "sheeta": "sheeta",  # guna context
    "tikshna": "tikshna", "sharp": "tikshna",
    "manda": "manda", "slow": "manda", "dull": "manda",
    "sthira": "sthira", "stable": "sthira",
    "sara": "sara", "flowing": "sara",
    "mridu": "mridu", "soft": "mridu",
    "kathina": "kathina", "hard": "kathina",
    "picchila": "picchila", "slimy": "picchila",
    "vishada": "vishada", "clear": "vishada",
}

# Devanagari to IAST character-level mapping for common characters
# Used as fallback when indic_transliteration is not available
_DEVANAGARI_TO_IAST: Final[dict[str, str]] = {
    "अ": "a", "आ": "a", "इ": "i", "ई": "i", "उ": "u", "ऊ": "u",
    "ऋ": "r", "ए": "e", "ऐ": "ai", "ओ": "o", "औ": "au",
    "क": "k", "ख": "kh", "ग": "g", "घ": "gh", "ङ": "n",
    "च": "c", "छ": "ch", "ज": "j", "झ": "jh", "ञ": "n",
    "ट": "t", "ठ": "th", "ड": "d", "ढ": "dh", "ण": "n",
    "त": "t", "थ": "th", "द": "d", "ध": "dh", "न": "n",
    "प": "p", "फ": "ph", "ब": "b", "भ": "bh", "म": "m",
    "य": "y", "र": "r", "ल": "l", "व": "v",
    "श": "sh", "ष": "sh", "स": "s", "ह": "h",
    "ा": "a", "ि": "i", "ी": "i", "ु": "u", "ू": "u",
    "े": "e", "ै": "ai", "ो": "o", "ौ": "au",
    "ं": "m", "ः": "h", "्": "",
    "ळ": "l", "ऑ": "o",
}


# ---------------------------------------------------------------------------
# Core normalizer
# ---------------------------------------------------------------------------

@dataclass
class NormalizationResult:
    normalized: str
    original: str
    script_detected: str  # "latin", "devanagari", "mixed", "empty"
    transliteration_used: bool = False
    warnings: list[str] = field(default_factory=list)


class MultilingualNormalizer:
    """
    Canonical name normalization for alias registry lookups.

    All outputs are lowercase ASCII, diacritic-stripped, whitespace-normalized.
    Safe as SQL column values and Python dict keys.
    """

    # Parenthetical annotations to strip: "Ghee (Go Ghrita)" → "Ghee"
    _PARENTHETICAL = re.compile(r"\s*\([^)]*\)")
    # Trailing punctuation
    _TRAILING_PUNCT = re.compile(r"[,\.\-;:]+$")
    # Internal whitespace collapse
    _WHITESPACE = re.compile(r"\s+")
    # Devanagari Unicode range
    _DEVANAGARI = re.compile(r"[ऀ-ॿঀ-৿]+")

    def normalize(self, raw: str) -> NormalizationResult:
        """
        8-step normalization producing a canonical lookup key.

        Steps:
          1. Detect script and transliterate Devanagari → Latin if needed
          2. Lowercase
          3. Strip parenthetical annotations
          4. Unicode NFD decomposition
          5. Strip combining characters (diacritics, vowel signs)
          6. Encode ASCII, drop non-ASCII
          7. Trailing punctuation removal
          8. Internal whitespace collapse and strip
        """
        if not raw or not raw.strip():
            return NormalizationResult(
                normalized="", original=raw or "", script_detected="empty",
                warnings=["empty input"]
            )

        original = raw
        warnings: list[str] = []
        transliteration_used = False

        # Step 1: Detect script
        has_devanagari = bool(self._DEVANAGARI.search(raw))
        script_detected = "devanagari" if has_devanagari else "latin"

        if has_devanagari:
            raw = self._transliterate_devanagari(raw)
            transliteration_used = True
            if not raw.strip():
                warnings.append(
                    f"Devanagari transliteration produced empty string for input: {original!r}"
                )

        # Step 2: Lowercase
        s = raw.strip().lower()

        # Step 3: Strip parenthetical annotations
        s = self._PARENTHETICAL.sub("", s).strip()

        # Step 4: Unicode NFD decomposition (separates base chars from diacritics)
        s = unicodedata.normalize("NFD", s)

        # Step 5: Strip combining characters (category "Mn" = non-spacing marks)
        s = "".join(c for c in s if unicodedata.category(c) != "Mn")

        # Step 6: Encode ASCII, drop non-ASCII residuals
        s = s.encode("ascii", errors="ignore").decode("ascii")

        # Step 7: Remove trailing punctuation
        s = self._TRAILING_PUNCT.sub("", s).strip()

        # Step 8: Collapse internal whitespace
        s = self._WHITESPACE.sub(" ", s).strip()

        return NormalizationResult(
            normalized=s,
            original=original,
            script_detected=script_detected,
            transliteration_used=transliteration_used,
            warnings=warnings,
        )

    def normalize_str(self, raw: str) -> str:
        """Convenience method returning just the normalized string."""
        return self.normalize(raw).normalized

    def normalize_dosha(self, raw: str) -> str | None:
        """Normalize a dosha name to canonical form. Returns None if unrecognized."""
        key = self.normalize_str(raw).lower()
        return DOSHA_VARIANTS.get(key)

    def normalize_rasa(self, raw: str) -> str | None:
        """Normalize a rasa (taste) name. Returns None if unrecognized."""
        key = self.normalize_str(raw).lower()
        return RASA_VARIANTS.get(key)

    def normalize_virya(self, raw: str) -> str | None:
        """Normalize a virya (potency) name. Returns None if unrecognized."""
        key = self.normalize_str(raw).lower()
        return VIRYA_VARIANTS.get(key)

    def normalize_guna(self, raw: str) -> str | None:
        """Normalize a guna (quality) name. Returns None if unrecognized."""
        key = self.normalize_str(raw).lower()
        return GUNA_VARIANTS.get(key)

    def normalize_dosha_effect(self, raw: str) -> float | None:
        """
        Convert string dosha effect to numeric score.

        Returns: -1.0 (pacifies) | 0.0 (neutral) | +1.0 (aggravates) | None (unrecognized)
        """
        key = self.normalize_str(raw).lower()
        _MAP = {
            "pacifies": -1.0, "pacify": -1.0, "reduces": -1.0, "decrease": -1.0,
            "balances": -1.0, "balancing": -1.0, "reduces vata": -1.0,
            "aggravates": 1.0, "aggravate": 1.0, "increases": 1.0, "increase": 1.0,
            "imbalances": 1.0, "vitiate": 1.0,
            "neutral": 0.0, "n/a": 0.0, "na": 0.0, "none": 0.0, "no effect": 0.0,
        }
        return _MAP.get(key)

    def normalize_batch(self, names: list[str]) -> list[NormalizationResult]:
        """Normalize a list of names, returning results in the same order."""
        return [self.normalize(n) for n in names]

    def are_equivalent(self, name_a: str, name_b: str) -> bool:
        """
        Return True if two names normalize to the same string.
        Does NOT check the alias registry — use FoodEntityResolver for that.
        """
        return self.normalize_str(name_a) == self.normalize_str(name_b)

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _transliterate_devanagari(self, text: str) -> str:
        """
        Transliterate Devanagari characters to Latin equivalent.

        Tries indic_transliteration library first (accurate IAST);
        falls back to character-level lookup table if library unavailable.
        """
        try:
            from indic_transliteration import sanscript
            from indic_transliteration.sanscript import transliterate
            return transliterate(text, sanscript.DEVANAGARI, sanscript.IAST)
        except ImportError:
            return self._fallback_devanagari_transliterate(text)

    @staticmethod
    def _fallback_devanagari_transliterate(text: str) -> str:
        """Character-by-character lookup table fallback."""
        result = []
        for char in text:
            if char in _DEVANAGARI_TO_IAST:
                result.append(_DEVANAGARI_TO_IAST[char])
            elif unicodedata.category(char).startswith("M"):
                # Combining mark — handled by later NFD step; skip here
                pass
            elif ord(char) > 127:
                # Non-ASCII, non-Devanagari — skip
                pass
            else:
                result.append(char)
        return "".join(result)


# ---------------------------------------------------------------------------
# Module-level singleton for import convenience
# ---------------------------------------------------------------------------

_normalizer = MultilingualNormalizer()


def normalize_name(raw: str) -> str:
    """Module-level convenience: normalize a single name to its canonical key."""
    return _normalizer.normalize_str(raw)


def normalize_dosha(raw: str) -> str | None:
    return _normalizer.normalize_dosha(raw)


def normalize_rasa(raw: str) -> str | None:
    return _normalizer.normalize_rasa(raw)


def normalize_virya(raw: str) -> str | None:
    return _normalizer.normalize_virya(raw)


def normalize_guna(raw: str) -> str | None:
    return _normalizer.normalize_guna(raw)


def normalize_dosha_effect(raw: str) -> float | None:
    return _normalizer.normalize_dosha_effect(raw)
