#!/usr/bin/env python3
"""
Build a clean master Pathya-Apathya rules CSV from all available sources.

Outputs a verification-friendly CSV with these columns:
  condition, Dosha, FoodPattern, Classification, Reason, Source

Sources merged:
  1. Existing pathya_apathya_rules.csv seed rows
  2. Dr. Joshi structured condition rules from the prompt
  3. Vasant Lad-style dosha food rules from dosha_food_rules.csv
  4. ayurvedic_food_dishes_dataset_large.csv per-dosha recommendations
  5. ayurvedic_properties.csv-derived heuristic rules
  6. Optional AYUSH PDF text extraction via PyMuPDF, if available
"""

from __future__ import annotations

import csv
import re
import sys
from dataclasses import dataclass
from difflib import SequenceMatcher
from pathlib import Path
from typing import Iterable

import pandas as pd

BACKEND_ROOT = Path(__file__).resolve().parents[1]
PROJECT_ROOT = BACKEND_ROOT.parent
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

PATHYA_CSV = BACKEND_ROOT / "data" / "pathya_apathya_rules.csv"
DOSHA_FOOD_RULES_CSV = BACKEND_ROOT / "data" / "dosha_food_rules.csv"
AYUR_PROPS_CSV = BACKEND_ROOT / "data" / "ayurvedic_properties.csv"
LARGE_DATASET_CSV = PROJECT_ROOT / "Dataset" / "ayurvedic_food_dishes_dataset_large.csv"
AYUSH_PDF = PROJECT_ROOT / "Dataset" / "Ministry of AYUSH – Ayurvedic Pharmacopoeia of India.pdf"


def _norm(value: str) -> str:
    text = (value or "").strip().lower()
    text = re.sub(r"\s*\([^)]*\)", "", text)
    text = text.replace("&", " and ")
    text = re.sub(r"[^a-z0-9\s\-/]", " ", text)
    return " ".join(text.split())


def _clean_reason(value: str) -> str:
    text = " ".join((value or "").strip().split())
    return text


FOOD_ALIASES = {
    "dudhi": "bottle gourd",
    "lauki": "bottle gourd",
    "ghia": "bottle gourd",
    "padval": "snake gourd",
    "dodka": "ridge gourd",
    "karela": "bitter gourd",
    "methi saag": "fenugreek leaves",
    "palak": "spinach",
    "amla": "amla",
    "dalimb": "pomegranate",
    "anar": "pomegranate",
    "safarchand": "apple",
    "seb": "apple",
    "peru": "guava",
    "amrud": "guava",
    "jamun": "jamun",
    "chaas": "buttermilk",
    "takra": "buttermilk",
    "ghee": "ghee",
    "jowar": "jowar sorghum",
    "sorghum": "jowar sorghum",
    "bajra": "bajra pearl millet",
    "pearl millet": "bajra pearl millet",
    "ragi": "ragi finger millet",
    "nachni": "ragi finger millet",
    "finger millet": "ragi finger millet",
    "moong dal": "moong dal split",
    "mung dal": "moong dal split",
    "toor dal": "toor dal",
    "arhar dal": "toor dal",
    "masur dal": "masur dal",
    "red lentil": "masur dal",
    "harbhara": "chickpeas",
    "chana": "chickpeas",
    "rajma": "kidney beans",
    "urad": "urad dal",
    "kadhi": "buttermilk",
    "laasi": "lassi",
}


def _canon_food(value: str) -> str:
    normalized = _norm(value)
    return FOOD_ALIASES.get(normalized, normalized)


def _similarity(left: str, right: str) -> float:
    return SequenceMatcher(None, _canon_food(left), _canon_food(right)).ratio()


def _best_known_name(name: str, candidates: Iterable[str], threshold: float = 0.80) -> str | None:
    best_name = None
    best_score = 0.0
    for candidate in candidates:
        score = _similarity(name, candidate)
        if score > best_score:
            best_score = score
            best_name = candidate
    return best_name if best_score >= threshold else None


def _split_food_patterns(raw_patterns: str) -> list[str]:
    text = _clean_reason(raw_patterns)
    if not text:
        return []
    parts = re.split(r"\s*[;,/]\s*", text)
    return [part.strip() for part in parts if part.strip()]


def _load_existing_seed_rows() -> list[dict[str, str]]:
    if not PATHYA_CSV.exists():
        return []

    rows: list[dict[str, str]] = []
    with PATHYA_CSV.open("r", encoding="utf-8", newline="") as file_obj:
        filtered_lines = [line for line in file_obj if line.strip() and not line.lstrip().startswith("#")]

    if not filtered_lines:
        return []

    reader = csv.DictReader(filtered_lines)
    for row in reader:
        condition = (row.get("condition") or row.get("Condition") or row.get("Dosha") or "").strip()
        dosha = (row.get("Dosha") or row.get("dosha") or condition).strip().title()
        pattern = _clean_reason(row.get("FoodPattern") or row.get("food_pattern") or row.get("Item") or "")
        classification = (row.get("Classification") or row.get("classification") or "").strip().title()
        reason = _clean_reason(row.get("Reason") or row.get("reason") or "")
        source = _clean_reason(row.get("Source") or "Existing Seed")
        if not dosha or not pattern or classification not in {"Pathya", "Apathya"}:
            continue
        rows.append({
            "condition": condition or dosha.upper(),
            "Dosha": dosha,
            "FoodPattern": pattern,
            "Classification": classification,
            "Reason": reason,
            "Source": source,
        })
    return rows


def _explicit_condition_rows() -> list[dict[str, str]]:
    rows: list[dict[str, str]] = []

    def add(condition: str, dosha: str, foods: list[str], classification: str, reason: str, source: str) -> None:
        for food in foods:
            rows.append({
                "condition": condition,
                "Dosha": dosha,
                "FoodPattern": food,
                "Classification": classification,
                "Reason": reason,
                "Source": source,
            })

    add(
        "PRAMEHA",
        "Kapha",
        [
            "Barley", "Rice", "Jowar (Sorghum)", "Bajra (Pearl Millet)", "Ragi (Finger Millet)",
            "Horse Gram", "Moong Dal (Split)", "Masur Dal", "Bitter Gourd", "Methi (Fenugreek Leaves)",
            "Snake Gourd", "Bottle Gourd", "Turmeric", "Ginger", "Garlic", "Coriander", "Cumin", "Ajwain",
            "Amla (Indian Gooseberry)", "Pomegranate", "Jamun", "Guava",
        ],
        "Pathya",
        "Laghu-ruksha-tikta: reduces Kapha-Meda, improves Agni, and supports glycemic control.",
        "Dr. Joshi structured rules",
    )
    add(
        "PRAMEHA",
        "Kapha",
        ["Rice (new)", "White Flour", "Urad Dal", "Kidney Beans", "Banana", "Mango", "Sapota", "Potato", "Sweet Potato", "Cold Drinks", "Jaggery", "Sugar"],
        "Apathya",
        "Guru-madhura-snigdha increases Kapha-Meda and blood glucose.",
        "Dr. Joshi structured rules",
    )

    add(
        "CKD_3",
        "Kapha",
        ["Rice", "Jowar (Sorghum)", "Barley", "Moong Dal (Split)", "Bottle Gourd", "Snake Gourd", "Ridge Gourd", "Ash Gourd", "Cucumber", "Carrot", "Cabbage", "Cauliflower", "Pomegranate", "Fig", "Papaya", "Guava", "Ghee (small amount)", "Warm Water"],
        "Pathya",
        "Srotoshodhan: gentle, low protein, low potassium, and diuretic-friendly.",
        "Dr. Joshi structured rules",
    )
    add(
        "CKD_3",
        "Kapha",
        ["Excess Salt", "White Flour", "Papad", "Urad Dal", "Chickpeas", "Kidney Beans", "Soybeans", "Cold Drinks", "Packaged Juice", "Alcohol", "Red Meat", "Excess Dairy", "High Protein Foods"],
        "Apathya",
        "Vikshepak: increases renal load, potassium/phosphorus burden, and acidity.",
        "Dr. Joshi structured rules",
    )

    add(
        "ASHMARI",
        "Kapha",
        ["Rice", "Jowar (Sorghum)", "Barley", "Moong Dal (Split)", "Bottle Gourd", "Snake Gourd", "Ridge Gourd", "Ash Gourd", "Cucumber", "Carrot", "Cabbage", "Cauliflower", "Pomegranate", "Fig", "Papaya", "Guava", "Ghee (small amount)", "Warm Water", "Barley Water", "Coriander Water", "Horse Gram Kadha", "Coconut Water", "Gokhru Herbal Drink"],
        "Pathya",
        "Stone-pacifying, diuretic, and urinary-channel supportive.",
        "Dr. Joshi structured rules",
    )
    add(
        "ASHMARI",
        "Kapha",
        ["Tomato", "Spinach", "Beetroot", "Chocolate", "Nuts", "Excess Dairy"],
        "Apathya",
        "High oxalate / calcium-phosphate burden can aggravate stone formation.",
        "Dr. Joshi structured rules",
    )

    add(
        "NAFLD",
        "Kapha",
        ["Jowar (Sorghum)", "Bajra (Pearl Millet)", "Ragi (Finger Millet)", "Sattu", "Barley", "Rice", "Moong Dal (Split)", "Masur Dal", "Horse Gram", "Bottle Gourd", "Pumpkin", "Ridge Gourd", "Fenugreek", "Spinach", "Coriander", "Drumstick", "Amla", "Pomegranate", "Mosambi", "Papaya", "Apple", "Ghee (1-2 tsp)", "Olive Oil (small)", "Coffee (sugar-free)"],
        "Pathya",
        "Yakrit-shodhan: reduces Meda, supports bile flow, and lowers inflammation.",
        "Dr. Joshi structured rules",
    )
    add(
        "NAFLD",
        "Kapha",
        ["Fried Food", "Farsan", "Lassi", "Yogurt", "Ice Cream", "Fridge Food", "Red Meat", "Alcohol", "Sugar", "White Flour", "Fast Food", "Cold Drinks", "Energy Drinks", "Excess Coffee with Sugar"],
        "Apathya",
        "Yakrit-vikari: increases Meda, promotes hepatic stress, and blocks circulation.",
        "Dr. Joshi structured rules",
    )

    add(
        "AMAVATA",
        "Vata",
        ["Warm Food", "Rice", "Jowar (Sorghum)", "Bajra", "Ragi (Finger Millet)", "Sattu", "Moong Dal (Split)", "Toor Dal", "Masur Dal", "Horse Gram", "Bottle Gourd", "Snake Gourd", "Ridge Gourd", "Cluster Beans", "Drumstick", "Pumpkin", "Cucumber", "Amla", "Pomegranate", "Papaya", "Fenugreek Seeds (soaked)", "Ginger", "Garlic", "Turmeric", "Hing (Asafoetida)", "Ajwain"],
        "Pathya",
        "Ama-pachana + Vata-anulomana: supports digestion and reduces inflammatory stiffness.",
        "Dr. Joshi structured rules",
    )
    add(
        "AMAVATA",
        "Vata",
        ["Fridge/Cold Food", "Cold Drinks", "Ice Cream", "Yogurt", "Urad Dal", "Chickpeas", "Kidney Beans", "Black Eyed Peas", "New Rice", "Tomato", "Eggplant", "Potato", "Fried Items", "Bakery", "Packaged Food"],
        "Apathya",
        "Ama-kara + Vata-Kapha-vardhak: increases ama and joint inflammation.",
        "Dr. Joshi structured rules",
    )

    add(
        "VATARAKTA",
        "Pitta",
        ["Barley", "Rice", "Moong Dal (Split)", "Bottle Gourd", "Bitter Gourd", "Snake Gourd", "Cucumber", "Amla", "Pomegranate", "Coconut Water", "Buttermilk", "Ghee", "Ginger", "Turmeric", "Coriander"],
        "Pathya",
        "Rakta-shodhak: purifies blood, reduces uric acid, and balances Vata/Pitta.",
        "Dr. Joshi structured rules",
    )
    add(
        "VATARAKTA",
        "Pitta",
        ["Urad Dal", "Kidney Beans", "Green Peas", "Masur Dal", "Red Meat", "Fish (Sea)", "Alcohol", "Sour Foods", "Jaggery", "New Rice", "Fried Foods", "Very Spicy Food"],
        "Apathya",
        "Purina-yukta + Amla-Katu: increases uric acid and aggravates Pitta.",
        "Dr. Joshi structured rules",
    )

    add(
        "HTN",
        "Pitta",
        ["Barley", "Oats", "Rice", "Moong Dal (Split)", "Bottle Gourd", "Cucumber", "Carrot", "Spinach", "Coriander", "Garlic", "Amla", "Pomegranate", "Banana", "Watermelon", "Flaxseed", "Ghee (small)"],
        "Pathya",
        "Rakta-prasadana: low sodium, high potassium, and Vata-calming.",
        "Dr. Joshi structured rules",
    )
    add(
        "HTN",
        "Pitta",
        ["Salt", "Pickles", "Papad", "Fried Food", "Red Meat", "Excess Dairy", "Cold Drinks", "Alcohol", "Smoking", "Caffeine Excess"],
        "Apathya",
        "Vata-Pitta-vardhak: raises blood pressure and constricts vessels.",
        "Dr. Joshi structured rules",
    )

    add(
        "DYSLIPIDEMIA",
        "Kapha",
        ["Barley", "Ragi (Finger Millet)", "Jowar (Sorghum)", "Oats", "Moong Dal (Split)", "Horse Gram", "Fenugreek Seeds", "Garlic", "Onion", "Bitter Gourd", "Bottle Gourd", "Amla", "Pomegranate", "Guava", "Flaxseed", "Chia Seeds"],
        "Pathya",
        "Lekhan: reduces Meda, improves Agni, and lowers LDL.",
        "Dr. Joshi structured rules",
    )
    add(
        "DYSLIPIDEMIA",
        "Kapha",
        ["White Flour", "New Rice", "Potato", "Sweet Potato", "Banana", "Mango", "Fried Food", "Red Meat", "Butter", "Cheese", "Full Cream Dairy", "Jaggery", "Sugar", "Honey (excess)"],
        "Apathya",
        "Medo-vardhak: increases fat accumulation, Abhishyandi, and LDL.",
        "Dr. Joshi structured rules",
    )

    add(
        "HYPOTHYROID",
        "Kapha",
        ["Barley", "Rice", "Oats", "Moong Dal (Split)", "Freshwater Fish", "Iodized Salt (moderate)", "Dairy (moderate)"],
        "Pathya",
        "Supportive, moderate and stable foods for Galaganda.",
        "Dr. Joshi structured rules",
    )
    add(
        "HYPOTHYROID",
        "Kapha",
        ["Raw Cabbage", "Raw Cauliflower", "Raw Broccoli", "Soybeans", "Peanuts", "Millet (in excess)"],
        "Apathya",
        "Goitrogenic when consumed raw or in excess.",
        "Dr. Joshi structured rules",
    )

    add(
        "IBS",
        "Vata",
        ["Rice", "Moong Dal (Split)", "Buttermilk (Takra)", "Pomegranate", "Ripe Banana", "Boiled Vegetables", "Ginger", "Hing", "Ajwain", "Jeera Water", "Bel Fruit (Wood Apple)"],
        "Pathya",
        "Grahanidosha-hara: easy to digest, pachana, and mucosal support.",
        "Dr. Joshi structured rules",
    )
    add(
        "IBS",
        "Vata",
        ["Raw Food", "Cold Food", "Fried Food", "Urad Dal", "Kidney Beans", "Cabbage", "Raw Onion", "Alcohol", "Cold Drinks", "Spicy Food Excess"],
        "Apathya",
        "Agni-nashaka: causes fermentation, gas, and digestive irritation.",
        "Dr. Joshi structured rules",
    )

    add(
        "OBESITY",
        "Kapha",
        ["Barley", "Ragi", "Jowar", "Horse Gram", "Bitter Gourd", "Bottle Gourd", "Drumstick", "Fenugreek", "Garlic", "Ginger", "Turmeric", "Amla", "Guava", "Pomegranate"],
        "Pathya",
        "Lekhan-Deepana: scraping fat while improving metabolism.",
        "Dr. Joshi structured rules",
    )
    add(
        "OBESITY",
        "Kapha",
        ["Rice (excess)", "Wheat (excess)", "Potato", "Sweet Potato", "Banana", "Mango", "Jaggery", "Sugar", "Fried Food", "Bakery", "Dairy Excess", "Alcohol"],
        "Apathya",
        "Medo-vardhak: promotes fat accumulation and Kapha increase.",
        "Dr. Joshi structured rules",
    )

    return rows


def _load_dosha_food_rules() -> list[dict[str, str]]:
    if not DOSHA_FOOD_RULES_CSV.exists():
        return []
    rows: list[dict[str, str]] = []
    with DOSHA_FOOD_RULES_CSV.open("r", encoding="utf-8", newline="") as file_obj:
        reader = csv.DictReader(file_obj)
        for row in reader:
            dosha = (row.get("Dosha") or "").strip().title()
            item = _clean_reason(row.get("Item") or "")
            effect = (row.get("Effect") or "").strip().title()
            if not dosha or not item:
                continue
            if effect not in {"Pacifies", "Aggravates", "Neutral", "Moderate"}:
                continue
            classification = "Pathya" if effect in {"Pacifies", "Moderate"} else ("Apathya" if effect == "Aggravates" else None)
            if not classification:
                continue
            rows.append({
                "condition": dosha.upper(),
                "Dosha": dosha,
                "FoodPattern": item,
                "Classification": classification,
                "Reason": f"Derived from dosha_food_rules.csv ({effect}).",
                "Source": "dosha_food_rules.csv",
            })
    return rows


def _load_large_dataset_rows() -> list[dict[str, str]]:
    if not LARGE_DATASET_CSV.exists():
        return []

    df = pd.read_csv(LARGE_DATASET_CSV, encoding="utf-8", encoding_errors="replace")
    rows: list[dict[str, str]] = []
    for _, record in df.iterrows():
        food_name = _clean_reason(str(record.get("Food_Item", "")))
        if not food_name:
            continue
        for dosha, column in (
            ("Vata", "Vata_Recommendation"),
            ("Pitta", "Pitta_Recommendation"),
            ("Kapha", "Kapha_Recommendation"),
        ):
            recommendation = _clean_reason(str(record.get(column, ""))).title()
            if recommendation not in {"Favor", "Avoid", "Moderate", "Neutral"}:
                continue
            classification = "Pathya" if recommendation in {"Favor", "Moderate", "Neutral"} else "Apathya"
            condition = dosha.upper()
            rows.append({
                "condition": condition,
                "Dosha": dosha,
                "FoodPattern": food_name,
                "Classification": classification,
                "Reason": f"Derived from ayurvedic_food_dishes_dataset_large.csv ({recommendation}).",
                "Source": "ayurvedic_food_dishes_dataset_large.csv",
            })
    return rows


def _load_properties_rows() -> list[dict[str, str]]:
    if not AYUR_PROPS_CSV.exists():
        return []

    rows: list[dict[str, str]] = []
    with AYUR_PROPS_CSV.open("r", encoding="utf-8", newline="") as file_obj:
        reader = csv.DictReader(file_obj)
        for row in reader:
            item = _clean_reason(row.get("item") or "")
            if not item:
                continue

            rasa = _clean_reason(row.get("rasa") or "").lower()
            virya = _clean_reason(row.get("virya") or "").lower()

            if any(token in rasa for token in ("sweet", "astringent")) or "cool" in virya:
                rows.append({
                    "condition": "PITTA",
                    "Dosha": "Pitta",
                    "FoodPattern": item,
                    "Classification": "Pathya",
                    "Reason": "Derived from ayurvedic_properties.csv: cooling/sweet/astringent profile.",
                    "Source": "ayurvedic_properties.csv",
                })
            if any(token in rasa for token in ("bitter", "pungent")) or "hot" in virya or "heating" in virya:
                rows.append({
                    "condition": "KAPHA",
                    "Dosha": "Kapha",
                    "FoodPattern": item,
                    "Classification": "Pathya",
                    "Reason": "Derived from ayurvedic_properties.csv: heating/bitter/pungent profile.",
                    "Source": "ayurvedic_properties.csv",
                })
            if "sour" in rasa or "salty" in rasa:
                rows.append({
                    "condition": "PITTA",
                    "Dosha": "Pitta",
                    "FoodPattern": item,
                    "Classification": "Apathya",
                    "Reason": "Derived from ayurvedic_properties.csv: sour/salty profile can aggravate Pitta.",
                    "Source": "ayurvedic_properties.csv",
                })
    return rows


def _extract_ayush_rows() -> list[dict[str, str]]:
    if not AYUSH_PDF.exists():
        return []

    try:
        import fitz  # PyMuPDF
    except Exception:
        return []

    rows: list[dict[str, str]] = []
    try:
        doc = fitz.open(str(AYUSH_PDF))
    except Exception:
        return []

    try:
        for page in doc:
            text = page.get_text("text") or ""
            if not text:
                continue
            for raw_line in text.splitlines():
                line = _clean_reason(raw_line)
                if not line:
                    continue
                lowered = line.lower()
                if "pathya" in lowered and "apathya" in lowered:
                    continue
                if "pathya" in lowered:
                    rows.append({
                        "condition": "AYUSH",
                        "Dosha": "Kapha",
                        "FoodPattern": line[:120],
                        "Classification": "Pathya",
                        "Reason": "Extracted heuristically from AYUSH PDF text.",
                        "Source": AYUSH_PDF.name,
                    })
                elif "apathya" in lowered:
                    rows.append({
                        "condition": "AYUSH",
                        "Dosha": "Kapha",
                        "FoodPattern": line[:120],
                        "Classification": "Apathya",
                        "Reason": "Extracted heuristically from AYUSH PDF text.",
                        "Source": AYUSH_PDF.name,
                    })
    finally:
        doc.close()
    return rows


def _dedupe_rows(rows: Iterable[dict[str, str]]) -> list[dict[str, str]]:
    merged: dict[tuple[str, str, str, str], dict[str, str]] = {}
    for row in rows:
        condition = _clean_reason(row.get("condition") or "").upper() or "GENERAL"
        dosha = _clean_reason(row.get("Dosha") or "").title()
        pattern = _clean_reason(row.get("FoodPattern") or "")
        classification = _clean_reason(row.get("Classification") or "").title()
        reason = _clean_reason(row.get("Reason") or "")
        source = _clean_reason(row.get("Source") or "")
        if not dosha or not pattern or classification not in {"Pathya", "Apathya"}:
            continue

        key = (condition, dosha, _canon_food(pattern), classification)
        if key not in merged:
            merged[key] = {
                "condition": condition,
                "Dosha": dosha,
                "FoodPattern": pattern,
                "Classification": classification,
                "Reason": reason,
                "Source": source,
            }
            continue

        existing = merged[key]
        if not existing["Reason"] and reason:
            existing["Reason"] = reason
        if source and source not in existing["Source"]:
            existing["Source"] = "; ".join(filter(None, [existing["Source"], source]))

    return sorted(merged.values(), key=lambda row: (row["condition"], row["Dosha"], row["Classification"], row["FoodPattern"]))


def main() -> None:
    rows: list[dict[str, str]] = []
    rows.extend(_load_existing_seed_rows())
    rows.extend(_explicit_condition_rows())
    rows.extend(_load_dosha_food_rules())
    rows.extend(_load_large_dataset_rows())
    rows.extend(_load_properties_rows())
    rows.extend(_extract_ayush_rows())

    final_rows = _dedupe_rows(rows)

    with PATHYA_CSV.open("w", encoding="utf-8", newline="") as file_obj:
        writer = csv.DictWriter(
            file_obj,
            fieldnames=["condition", "Dosha", "FoodPattern", "Classification", "Reason", "Source"],
        )
        writer.writeheader()
        writer.writerows(final_rows)

    conditions = sorted({row["condition"] for row in final_rows})
    print(f"Total rules: {len(final_rows)}")
    print(f"Conditions covered: {len(conditions)}")
    print(conditions)


if __name__ == "__main__":
    main()
