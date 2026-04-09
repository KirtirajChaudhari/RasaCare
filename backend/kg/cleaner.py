from __future__ import annotations

import re

DOSHAS = {"vata": "Vata", "pitta": "Pitta", "kapha": "Kapha"}
ALLOWED_CHARS_RE = re.compile(r"[^\w\s.,;:()\-'/]", re.UNICODE)
WS_RE = re.compile(r"\s+")


def clean_text(text: str) -> str:
    text = text.replace("\x00", " ")
    text = ALLOWED_CHARS_RE.sub(" ", text)
    text = WS_RE.sub(" ", text).strip()
    text = text.lower()
    for raw, normalized in DOSHAS.items():
        text = re.sub(rf"\b{raw}\b", normalized, text, flags=re.IGNORECASE)
    return text
