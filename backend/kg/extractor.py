from __future__ import annotations

import re
from dataclasses import dataclass

import spacy
from spacy.language import Language
from spacy.matcher import PhraseMatcher
from spacy.tokens import Doc, Span

WS_RE = re.compile(r"\s+")

DOSHAS = {"vata": "Vata", "pitta": "Pitta", "kapha": "Kapha"}

FOOD_TERMS = {
    "ghee",
    "milk",
    "rice",
    "barley",
    "wheat",
    "mung",
    "lentils",
    "yogurt",
    "curd",
    "honey",
    "sesame",
    "almond",
    "ginger tea",
    "buttermilk",
    "pomegranate",
    "coconut water",
}

HERB_TERMS = {
    "ashwagandha",
    "triphala",
    "brahmi",
    "turmeric",
    "ginger",
    "amla",
    "neem",
    "tulsi",
    "shatavari",
    "guduchi",
    "licorice",
    "trikatu",
    "haritaki",
}

ACTIVE_FOOD_TERMS = set(FOOD_TERMS)
ACTIVE_HERB_TERMS = set(HERB_TERMS)

RELATION_MAP = {
    "pacify": "pacifies",
    "aggravate": "aggravates",
    "increase": "increases",
    "reduce": "reduces",
}

DOSHA_ORDER = ("Vata", "Pitta", "Kapha")

AGGRAVATE_PATTERNS = {"aggravates", "provokes", "worsens"}
INCREASE_PATTERNS = {"increases", "vardhaka", "vrddhikara"}

PACIFY_PATTERNS = {"pacifies", "alleviates", "shamaka", "hara"}
REDUCE_PATTERNS = {"reduces", "decreases"}

NOISY_HINTS = {
    "adhyaya",
    "chapter",
    "features",
    "functions",
    "knowledge",
    "constituents",
}


@dataclass
class Triple:
    subject: str
    relation: str
    object: str
    source_document: str
    subject_type: str
    object_type: str


def infer_entity_type(text: str) -> str:
    lowered = text.lower().strip()
    if lowered in {"vata", "pitta", "kapha"}:
        return "Dosha"

    for term in ACTIVE_FOOD_TERMS:
        if lowered == term or re.search(rf"\b{re.escape(term)}\b", lowered):
            return "Food"

    for term in ACTIVE_HERB_TERMS:
        if lowered == term or re.search(rf"\b{re.escape(term)}\b", lowered):
            return "Herb"

    return "Entity"


def set_dynamic_terms(food_terms: set[str] | None = None, herb_terms: set[str] | None = None) -> None:
    global ACTIVE_FOOD_TERMS, ACTIVE_HERB_TERMS

    normalized_foods = {
        " ".join(str(term).strip().lower().split())
        for term in (food_terms or set())
        if str(term).strip()
    }
    normalized_herbs = {
        " ".join(str(term).strip().lower().split())
        for term in (herb_terms or set())
        if str(term).strip()
    }

    ACTIVE_FOOD_TERMS = set(FOOD_TERMS) | normalized_foods
    ACTIVE_HERB_TERMS = set(HERB_TERMS) | normalized_herbs


def _canonicalize_entity(text: str, terms: set[str]) -> str:
    lowered = text.lower().strip()
    matches = [term for term in terms if re.search(rf"\b{re.escape(term)}\b", lowered)]
    if not matches:
        return normalize_phrase(text)
    best = sorted(matches, key=len, reverse=True)[0]
    return normalize_phrase(best)


def _is_compact_phrase(text: str) -> bool:
    words = text.split()
    if not (1 <= len(words) <= 6):
        return False
    if len(text) > 60:
        return False
    lowered = text.lower()
    if any(ch.isdigit() for ch in lowered):
        return False
    if any(hint in lowered for hint in NOISY_HINTS):
        return False
    return True


def _is_valid_triple_candidate(subject: str, obj: str, subject_type: str, object_type: str) -> bool:
    if not _is_compact_phrase(subject) or not _is_compact_phrase(obj):
        return False

    # Keep relation targets clinically meaningful for this MVP:
    # we only retain triples ending at a recognized Dosha.
    if object_type != "Dosha":
        return False

    # Keep clinically useful triples only: subject should be a food/herb.
    if subject_type not in {"Food", "Herb"}:
        return False

    return True


def _find_subject_terms(sentence_text: str) -> list[str]:
    matches: list[str] = []
    for term in sorted(ACTIVE_FOOD_TERMS | ACTIVE_HERB_TERMS, key=len, reverse=True):
        if re.search(rf"\b{re.escape(term)}\b", sentence_text):
            matches.append(term)
    return matches


def _relation_from_sentence(sentence_text: str, dosha: str) -> str | None:
    lowered = sentence_text.lower()
    dosha_l = dosha.lower()

    for marker in AGGRAVATE_PATTERNS:
        if re.search(rf"\b{marker}\b.*\b{dosha_l}\b|\b{dosha_l}\b.*\b{marker}\b", lowered):
            return "aggravates"

    for marker in INCREASE_PATTERNS:
        if marker in {"vardhaka", "vrddhikara"}:
            if re.search(rf"\b{dosha_l}\s*{marker}\b|\b{dosha_l}{marker}\b", lowered):
                return "increases"
        elif re.search(rf"\b{marker}\b.*\b{dosha_l}\b|\b{dosha_l}\b.*\b{marker}\b", lowered):
            return "increases"

    for marker in PACIFY_PATTERNS:
        if marker in {"hara", "shamaka"}:
            if re.search(rf"\b{dosha_l}\s*{marker}\b|\b{dosha_l}{marker}\b", lowered):
                return "pacifies"
        elif re.search(rf"\b{marker}\b.*\b{dosha_l}\b|\b{dosha_l}\b.*\b{marker}\b", lowered):
            return "pacifies"

    for marker in REDUCE_PATTERNS:
        if re.search(rf"\b{marker}\b.*\b{dosha_l}\b|\b{dosha_l}\b.*\b{marker}\b", lowered):
            return "reduces"

    return None


def build_nlp(food_terms: set[str] | None = None, herb_terms: set[str] | None = None) -> tuple[Language, PhraseMatcher]:
    set_dynamic_terms(food_terms, herb_terms)
    try:
        nlp = spacy.load("en_core_web_sm")
    except OSError as exc:
        raise RuntimeError(
            "spaCy model 'en_core_web_sm' is missing. Run: python -m spacy download en_core_web_sm"
        ) from exc
    nlp.max_length = 2_000_000
    matcher = build_phrase_matcher(nlp)
    return nlp, matcher


def build_phrase_matcher(nlp: Language) -> PhraseMatcher:
    matcher = PhraseMatcher(nlp.vocab, attr="LOWER")
    matcher.add("FOOD", [nlp.make_doc(term) for term in sorted(ACTIVE_FOOD_TERMS)])
    matcher.add("HERB", [nlp.make_doc(term) for term in sorted(ACTIVE_HERB_TERMS)])
    matcher.add("DOSHA", [nlp.make_doc(term) for term in ("Vata", "Pitta", "Kapha")])
    return matcher


def extract_entities(doc: Doc, matcher: PhraseMatcher) -> list[dict[str, str]]:
    entities: list[dict[str, str]] = []
    seen: set[tuple[str, str]] = set()
    for match_id, start, end in matcher(doc):
        label = doc.vocab.strings[match_id]
        value = doc[start:end].text.strip()
        key = (value.lower(), label)
        if value and key not in seen:
            seen.add(key)
            entities.append({"text": value, "label": label})
    return entities


def normalize_phrase(text: str) -> str:
    text = re.sub(r"^[,;:\-\s]+|[,;:\-\s]+$", "", text)
    text = WS_RE.sub(" ", text).strip()
    for raw, normalized in DOSHAS.items():
        text = re.sub(rf"\b{raw}\b", normalized, text, flags=re.IGNORECASE)
    return text


def left_phrase(sent: Span, token_index: int) -> str:
    left_tokens = [t.text for t in sent[:token_index] if not t.is_punct]
    if not left_tokens:
        return ""
    chunk = " ".join(left_tokens).strip()
    parts = re.split(r"\b(and|but|or|which|that|who|while)\b", chunk, flags=re.IGNORECASE)
    candidate = parts[-1] if parts else chunk
    return normalize_phrase(candidate)


def right_phrase(sent: Span, token_index: int) -> str:
    right_tokens = [t.text for t in sent[token_index + 1:] if not t.is_punct]
    if not right_tokens:
        return ""
    chunk = " ".join(right_tokens).strip()
    parts = re.split(r"\b(and|but|or|because|as|which|that|who|while)\b", chunk, flags=re.IGNORECASE)
    candidate = parts[0] if parts else chunk
    return normalize_phrase(candidate)


def extract_triples(doc: Doc, source_name: str) -> list[Triple]:
    triples: list[Triple] = []
    seen: set[tuple[str, str, str, str]] = set()

    for sent in doc.sents:
        for idx, token in enumerate(sent):
            lemma = token.lemma_.lower().strip()
            if lemma not in RELATION_MAP:
                continue

            subject = left_phrase(sent, idx)
            obj = right_phrase(sent, idx)
            if not subject or not obj:
                continue

            subject_type = infer_entity_type(subject)
            if subject_type == "Food":
                subject = _canonicalize_entity(subject, ACTIVE_FOOD_TERMS)
            elif subject_type == "Herb":
                subject = _canonicalize_entity(subject, ACTIVE_HERB_TERMS)
            subject_type = infer_entity_type(subject)

            object_type = infer_entity_type(obj)
            if object_type == "Food":
                obj = _canonicalize_entity(obj, ACTIVE_FOOD_TERMS)
            elif object_type == "Herb":
                obj = _canonicalize_entity(obj, ACTIVE_HERB_TERMS)
            object_type = infer_entity_type(obj)

            triple = Triple(
                subject=subject,
                relation=RELATION_MAP[lemma],
                object=obj,
                source_document=source_name,
                subject_type=subject_type,
                object_type=object_type,
            )
            if not _is_valid_triple_candidate(
                triple.subject,
                triple.object,
                triple.subject_type,
                triple.object_type,
            ):
                continue
            key = (triple.subject.lower(), triple.relation, triple.object.lower(), triple.source_document)
            if key in seen:
                continue
            seen.add(key)
            triples.append(triple)

    # Fallback: rule-based sentence patterns for Ayurveda-style phrasing.
    # Example: "milk is kaphavardhaka", "ginger is vatahara".
    for sent in doc.sents:
        sentence_text = sent.text.strip().lower()
        if not sentence_text:
            continue

        subjects = _find_subject_terms(sentence_text)
        if not subjects:
            continue

        for dosha in DOSHA_ORDER:
            if dosha.lower() not in sentence_text:
                continue

            relation = _relation_from_sentence(sentence_text, dosha)
            if not relation:
                continue

            for subject in subjects:
                triple = Triple(
                    subject=normalize_phrase(subject),
                    relation=relation,
                    object=dosha,
                    source_document=source_name,
                    subject_type=infer_entity_type(subject),
                    object_type="Dosha",
                )
                if not _is_valid_triple_candidate(
                    triple.subject,
                    triple.object,
                    triple.subject_type,
                    triple.object_type,
                ):
                    continue

                key = (triple.subject.lower(), triple.relation, triple.object.lower(), triple.source_document)
                if key in seen:
                    continue
                seen.add(key)
                triples.append(triple)

    return triples
