"""
scrape_caraka.py
================
Scrape Pathya (wholesome) and Apathya (unwholesome) food data from
carakasamhitaonline.com disease pages via the Wayback Machine.

Produces: scraped_caraka_raw.json

Usage:
    python scrape_caraka.py
"""

from __future__ import annotations

import json
import re
import time
from pathlib import Path
from typing import Any

import requests
from bs4 import BeautifulSoup, Tag

# ──────────────────────────────────────────────────────────────────────────────
# Target disease pages  (RasaCare condition → Ayurvedic name → wiki page slug)
# ──────────────────────────────────────────────────────────────────────────────
DISEASE_MAP: list[dict[str, str]] = [
    {"condition": "Rheumatoid Arthritis", "ayurvedic": "Amavata",         "page": "Amavata"},
    {"condition": "Diabetes",             "ayurvedic": "Prameha",         "page": "Prameha_Chikitsa"},
    {"condition": "Gout",                 "ayurvedic": "Vatarakta",       "page": "Vatarakta"},
    {"condition": "Obesity",              "ayurvedic": "Sthoulya",        "page": "Sthoulya"},
    {"condition": "GERD",                 "ayurvedic": "Amlapitta",       "page": "Amlapitta"},
    {"condition": "CKD",                  "ayurvedic": "Mutrakrichra",    "page": "Mutrakrichra"},
    {"condition": "Kidney Stones",        "ayurvedic": "Ashmari",         "page": "Ashmari_Chikitsa"},
    {"condition": "Fatty Liver",          "ayurvedic": "Kamala",          "page": "Kamala"},
    {"condition": "Hypertension",         "ayurvedic": "Raktagata Vata",  "page": "Raktagata_Vata"},
    {"condition": "Osteoarthritis",       "ayurvedic": "Sandhigata Vata", "page": "Sandhigata_Vata"},
]

BASE_LIVE_URL = "https://carakasamhitaonline.com/index.php/{page}"
WAYBACK_API   = "https://web.archive.org/web/2/{url}"   # latest snapshot
WAYBACK_CDX   = "https://web.archive.org/cdx/search/cdx"

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "RasaCare-Academic-Scraper/1.0 (Ayurvedic diet research)"
    ),
}
DELAY_SECONDS = 3          # polite delay between requests
OUTPUT_FILE   = Path(__file__).parent / "scraped_caraka_raw.json"


# ──────────────────────────────────────────────────────────────────────────────
# Helpers
# ──────────────────────────────────────────────────────────────────────────────

def _clean_text(tag: Tag) -> str:
    """Strip reference markers like [1][2] and excess whitespace from text."""
    text = tag.get_text(separator=" ", strip=True)
    # Remove [n] style references
    text = re.sub(r"\s*\[\d+\]\s*", " ", text)
    # Collapse whitespace
    text = re.sub(r"\s+", " ", text).strip()
    return text


def _extract_citations(tag: Tag) -> list[str]:
    """Pull shloka citation text from <sup> / <ref> elements in a section."""
    citations: list[str] = []
    for sup in tag.find_all("sup"):
        ref_link = sup.find("a")
        if ref_link:
            title = ref_link.get("title", "")
            if title:
                citations.append(title)
    return citations


def _find_section_content(soup: BeautifulSoup, keywords: list[str]) -> tuple[list[str], list[str]]:
    """
    Find a section whose mw-headline contains any of *keywords*,
    then collect list items (<li>) from the immediately following content
    until the next heading of equal or higher level.

    Returns (food_items, citations).
    """
    food_items: list[str] = []
    citations: list[str] = []

    # Try mw-headline spans first (standard MediaWiki)
    headlines = soup.find_all("span", class_="mw-headline")
    for headline in headlines:
        headline_text = headline.get_text(strip=True).lower()
        if not any(kw in headline_text for kw in keywords):
            continue

        # Found the section — walk siblings of the parent heading element
        heading_tag = headline.parent  # <h2> or <h3>
        if not heading_tag:
            continue

        heading_level = heading_tag.name  # e.g. "h2", "h3"

        for sibling in heading_tag.find_next_siblings():
            # Stop at next heading of same or higher level
            if sibling.name and re.match(r"h[1-6]", sibling.name):
                sib_level = sibling.name
                if sib_level <= heading_level:
                    break

            # Collect list items
            if sibling.name in ("ol", "ul"):
                for li in sibling.find_all("li", recursive=False):
                    item = _clean_text(li)
                    if item:
                        food_items.append(item)
                    citations.extend(_extract_citations(li))

            # Also grab paragraph text as fallback
            elif sibling.name == "p":
                text = _clean_text(sibling)
                if text and len(text) > 10:
                    food_items.append(text)
                citations.extend(_extract_citations(sibling))

            # Tables sometimes hold structured data
            elif sibling.name == "table":
                for td in sibling.find_all("td"):
                    text = _clean_text(td)
                    if text and len(text) > 3:
                        food_items.append(text)

    # De-duplicate while preserving order
    seen: set[str] = set()
    unique: list[str] = []
    for item in food_items:
        key = item.lower()
        if key not in seen:
            seen.add(key)
            unique.append(item)

    return unique, list(set(citations))


def _fetch_page(page_slug: str) -> BeautifulSoup | None:
    """
    Fetch a carakasamhitaonline.com page.
    Strategy: try Wayback Machine first, then live site as fallback.
    """
    live_url = BASE_LIVE_URL.format(page=page_slug)
    wayback_url = WAYBACK_API.format(url=live_url)

    # Try Wayback Machine
    for attempt, url in enumerate([wayback_url, live_url], 1):
        source = "Wayback Machine" if attempt == 1 else "live site"
        try:
            print(f"  → Trying {source}... ", end="", flush=True)
            resp = requests.get(url, headers=HEADERS, timeout=30)
            if resp.status_code == 200:
                print(f"OK ({len(resp.content)//1024} KB)")
                return BeautifulSoup(resp.content, "lxml")
            else:
                print(f"HTTP {resp.status_code}")
        except requests.RequestException as exc:
            print(f"FAILED ({exc.__class__.__name__})")

    return None


# ──────────────────────────────────────────────────────────────────────────────
# Main scraping logic
# ──────────────────────────────────────────────────────────────────────────────

def scrape_all() -> dict[str, Any]:
    """Scrape all disease pages and return structured data."""
    results: dict[str, Any] = {}

    for idx, disease in enumerate(DISEASE_MAP, 1):
        name = disease["ayurvedic"]
        slug = disease["page"]
        condition = disease["condition"]

        print(f"\n[{idx}/{len(DISEASE_MAP)}] {name} ({condition})")
        print(f"  Page: {slug}")

        soup = _fetch_page(slug)
        if not soup:
            print(f"  ✗ Could not fetch page — SKIPPING")
            results[name] = {
                "condition_english": condition,
                "pathya": [],
                "apathya": [],
                "citations": [],
                "source_url": BASE_LIVE_URL.format(page=slug),
                "status": "fetch_failed",
            }
            continue

        # Extract Pathya section
        pathya_keywords = ["pathya", "wholesome", "beneficial", "recommended diet",
                           "recommended food", "dietary recommendation"]
        pathya_items, pathya_cit = _find_section_content(soup, pathya_keywords)

        # Extract Apathya section
        apathya_keywords = ["apathya", "unwholesome", "avoid", "contraindicated",
                            "harmful", "prohibited"]
        apathya_items, apathya_cit = _find_section_content(soup, apathya_keywords)

        all_citations = list(set(pathya_cit + apathya_cit))

        # Also try to extract from "Chikitsa" (treatment) or "Nidana" sections
        # if pathya/apathya sections are thin
        if len(pathya_items) < 2 and len(apathya_items) < 2:
            print("  ⚠ Thin results — trying treatment/management sections...")
            treatment_keywords = ["chikitsa", "treatment", "management",
                                  "diet", "ahara", "anna"]
            extra_items, extra_cit = _find_section_content(soup, treatment_keywords)
            if extra_items:
                # Put these as pathya since treatment sections often list
                # recommended foods
                pathya_items.extend(extra_items)
                all_citations.extend(extra_cit)

        status = "ok" if (pathya_items or apathya_items) else "no_pathya_apathya_found"

        results[name] = {
            "condition_english": condition,
            "pathya": pathya_items,
            "apathya": apathya_items,
            "citations": all_citations,
            "source_url": BASE_LIVE_URL.format(page=slug),
            "status": status,
        }

        pathya_count = len(pathya_items)
        apathya_count = len(apathya_items)
        print(f"  ✓ Pathya: {pathya_count} items, Apathya: {apathya_count} items")
        if status == "no_pathya_apathya_found":
            print(f"  ⚠ WARNING: No Pathya/Apathya sections detected!")

        # Be polite
        if idx < len(DISEASE_MAP):
            print(f"  ⏳ Waiting {DELAY_SECONDS}s...")
            time.sleep(DELAY_SECONDS)

    return results


def print_summary(results: dict[str, Any]) -> None:
    """Print a summary table of scraping results."""
    print("\n" + "=" * 70)
    print("SCRAPING SUMMARY")
    print("=" * 70)
    print(f"{'Condition':<25} {'Pathya':>8} {'Apathya':>8} {'Status':<20}")
    print("-" * 70)

    total_pathya = 0
    total_apathya = 0
    for name, data in results.items():
        p = len(data["pathya"])
        a = len(data["apathya"])
        total_pathya += p
        total_apathya += a
        status_icon = "✓" if data["status"] == "ok" else "⚠"
        print(f"{name:<25} {p:>8} {a:>8} {status_icon} {data['status']}")

    print("-" * 70)
    print(f"{'TOTAL':<25} {total_pathya:>8} {total_apathya:>8}")
    print(f"\nTotal food items: {total_pathya + total_apathya}")
    print(f"Conditions scraped: {len(results)}")


def main() -> None:
    print("=" * 70)
    print("Caraka Samhita Online — Pathya/Apathya Scraper")
    print("Source: carakasamhitaonline.com (via Wayback Machine)")
    print("=" * 70)

    results = scrape_all()

    # Save raw JSON
    OUTPUT_FILE.write_text(
        json.dumps(results, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    print(f"\n✓ Raw data saved to: {OUTPUT_FILE}")

    print_summary(results)


if __name__ == "__main__":
    main()
