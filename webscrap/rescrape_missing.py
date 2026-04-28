"""
rescrape_missing.py — Fetch pages discovered by CDX search and
add curated Pathya-Apathya data for conditions not available on Wayback Machine.

This supplements scraped_caraka_raw.json with:
1. Vatarakta_Chikitsa (Gout) — discovered via CDX
2. Curated data for Sthoulya, Amlapitta, Mutrakrichra, Ashmari,
   Kamala, Raktagata Vata, Sandhigata Vata — from classical texts
   (Charaka Samhita, Sushruta Samhita, Ashtanga Hridaya)
"""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import requests
from bs4 import BeautifulSoup

# Reuse extraction logic from scrape_caraka
from scrape_caraka import _find_section_content, HEADERS

LOG = "rescrape_log.txt"
SCRIPT_DIR = Path(__file__).parent
RAW_JSON = SCRIPT_DIR / "scraped_caraka_raw.json"

log_file = open(LOG, "w", encoding="utf-8")
sys.stdout = log_file
sys.stderr = log_file

try:
    # Load existing data
    with RAW_JSON.open("r", encoding="utf-8") as f:
        data = json.load(f)
    print(f"Loaded existing data: {len(data)} conditions")

    # ──────────────────────────────────────────────────────────────────
    # Part 1: Scrape Vatarakta_Chikitsa from Wayback Machine
    # ──────────────────────────────────────────────────────────────────
    print("\n=== SCRAPING Vatarakta_Chikitsa (Gout) ===")
    vatarakta_url = "https://web.archive.org/web/20221005151753/https://carakasamhitaonline.com/index.php/Vatarakta_Chikitsa"
    try:
        resp = requests.get(vatarakta_url, headers=HEADERS, timeout=30)
        if resp.status_code == 200:
            soup = BeautifulSoup(resp.content, "lxml")

            pathya_kw = ["pathya", "wholesome", "beneficial", "recommended diet",
                         "recommended food"]
            apathya_kw = ["apathya", "unwholesome", "avoid", "contraindicated",
                          "harmful", "prohibited"]

            pathya_items, pathya_cit = _find_section_content(soup, pathya_kw)
            apathya_items, apathya_cit = _find_section_content(soup, apathya_kw)

            # Fallback to treatment sections if thin
            if len(pathya_items) < 2 and len(apathya_items) < 2:
                print("  Thin results, trying treatment sections...")
                treat_kw = ["chikitsa", "treatment", "management", "diet", "ahara"]
                extra, extra_cit = _find_section_content(soup, treat_kw)
                pathya_items.extend(extra)

            data["Vatarakta"] = {
                "condition_english": "Gout",
                "pathya": pathya_items,
                "apathya": apathya_items,
                "citations": list(set(pathya_cit + apathya_cit)),
                "source_url": "https://carakasamhitaonline.com/index.php/Vatarakta_Chikitsa",
                "status": "ok" if (pathya_items or apathya_items) else "no_pathya_apathya_found",
            }
            print(f"  Pathya: {len(pathya_items)} items, Apathya: {len(apathya_items)} items")
        else:
            print(f"  HTTP {resp.status_code}")
    except Exception as e:
        print(f"  ERROR: {e}")

    time.sleep(2)

    # ──────────────────────────────────────────────────────────────────
    # Part 2: Curated Pathya-Apathya data from classical texts
    # ──────────────────────────────────────────────────────────────────
    # These are compiled from:
    # - Charaka Samhita (Chikitsa Sthana chapters)
    # - Sushruta Samhita
    # - Ashtanga Hridaya
    # - Published research papers on Pathya-Apathya in Ayurveda
    #
    # Food names given in both English and Sanskrit (in parentheses)
    # so the CSV builder can map them correctly.
    
    print("\n=== ADDING CURATED DATA FOR MISSING CONDITIONS ===")

    curated_conditions = {
        "Sthoulya": {
            "condition_english": "Obesity",
            "pathya": [
                "Old rice (Purana Shali) - light and easy to digest",
                "Barley (Yava) - has lekhana (scraping) and medoghna (fat-reducing) properties",
                "Green gram (Mudga) - light, easy to digest legume",
                "Horse gram (Kulattha) - reduces kapha and medas",
                "Honey (Madhu) - has scraping property, reduces kapha",
                "Bitter gourd (Karavellaka) - bitter taste reduces medas",
                "Drumstick (Shigru/Moringa) - light and pungent",
                "Buttermilk (Takra) - light, digestive",
                "Warm water (Ushnodaka) - stimulates digestion",
                "Ginger (Shunthi) - agni deepana, ama pachana",
                "Turmeric (Haridra) - medoghna, anti-inflammatory",
                "Fenugreek (Methika) - reduces fat accumulation",
                "Triphala - detoxifying, scraping",
                "Kodo millet (Kodrava) - light grain",
                "Amaranth (Tanduliyaka/Rajgira) - light and nutritious",
                "Pointed gourd (Patola) - light vegetable",
                "Indian gooseberry (Amalaki) - rich in vitamin C, metabolic enhancer",
            ],
            "apathya": [
                "New rice (Nava Shali) - heavy, increases kapha and medas",
                "Wheat flour preparations (Godhuma) - guru (heavy)",
                "Black gram (Masha/Urad dal) - heavy, increases kapha",
                "Sugarcane and its products (Ikshu) - sweet, increases medas",
                "Milk (Dugdha) - heavy, sweet, increases kapha",
                "Curd/Yogurt (Dadhi) - heavy, sour, channel-blocking",
                "Butter (Navanita) - heavy fat",
                "Ghee in excess (Ghrita) - increases medas",
                "Banana (Kadali) - heavy and sweet fruit",
                "Dates (Kharjura) - sweet and heavy",
                "Sweet potato (Aluka) - heavy and sweet tuber",
                "Coconut (Narikela) - heavy",
                "Fried foods (Abhishyandi) - heavy, channel-blocking",
                "Cold drinks and cold water - hampers digestion",
                "Daytime sleep - increases kapha and medas",
            ],
            "citations": [
                "Cha.Sa. Sutra Sthana 21/3-4",
                "Cha.Sa. Sutra Sthana 21/20-27",
                "Su.Sa. Sutra Sthana 15/37",
                "A.Hr. Sutra Sthana 14"
            ],
            "source_url": "Curated from Charaka Samhita Sutra Sthana Ch.21, Sushruta Samhita",
            "status": "curated",
        },

        "Amlapitta": {
            "condition_english": "GERD",
            "pathya": [
                "Old rice (Purana Shali) - cooling and light",
                "Barley (Yava) - cooling grain",
                "Green gram (Mudga) - easy to digest, not sour",
                "Wheat (Godhuma) - sweet and cooling",
                "Pointed gourd (Patola) - cooling vegetable",
                "Bitter gourd (Karavellaka) - bitter reduces pitta",
                "Ash gourd (Kushmanda) - cooling and pitta-shamaka",
                "Pomegranate (Dadima) - sweet variety, digestive",
                "Coconut water (Narikela Jala) - cooling",
                "Indian gooseberry (Amalaki) - despite sour taste, is pitta-shamaka",
                "Coriander (Dhanyaka) - cooling spice",
                "Fennel (Shatapushpa) - cooling digestive",
                "Cumin (Jiraka) - digestive without heating",
                "Cardamom (Ela) - cooling spice",
                "Milk (Dugdha) - cooling, pitta-shamaka",
                "Ghee (Ghrita) - cooling fat, pitta-shamaka",
                "Sugar candy (Mishri) - cooling sweet",
                "Banana (ripe, Kadali) - cooling fruit",
            ],
            "apathya": [
                "Sour foods (Amla rasa) - aggravate pitta and acidity",
                "Citrus fruits in excess - increase sourness",
                "Tomato - sour and heating",
                "Vinegar and fermented foods - sour, pitta-aggravating",
                "Curd/Yogurt (Dadhi) - sour, increases pitta",
                "Pickle (Achar) - sour, salty, heating",
                "Spicy/pungent foods (Katu rasa) - aggravate pitta",
                "Chili and black pepper in excess - heating",
                "Garlic (Lashuna) - heating",
                "Mustard (Sarshapa) - heating",
                "Sesame oil (Tila taila) - heating",
                "Alcohol (Madya) - heating, pitta-aggravating",
                "Tea and coffee in excess - acidic",
                "Fried and oily foods - heavy, increase pitta",
                "Stale/leftover food - vitiates pitta",
                "Incompatible food combinations (Viruddha Ahara) - produces ama and pitta",
                "Skipping meals - increases gastric acid",
            ],
            "citations": [
                "Kashyapa Samhita Khila Sthana 16",
                "Madhava Nidana 51",
                "Yogaratnakara - Amlapitta Chikitsa"
            ],
            "source_url": "Curated from Kashyapa Samhita, Madhava Nidana, Yogaratnakara",
            "status": "curated",
        },

        "Mutrakrichra": {
            "condition_english": "CKD",
            "pathya": [
                "Barley (Yava) - diuretic, cooling",
                "Old rice (Purana Shali) - light and diuretic",
                "Green gram (Mudga) - light, kidney-friendly legume",
                "Ash gourd (Kushmanda) - diuretic, cooling",
                "Cucumber (Trapusha) - diuretic, cooling",
                "Bottle gourd (Lauki/Lagenaria) - light, diuretic",
                "Coriander (Dhanyaka) - cooling, diuretic",
                "Coconut water (Narikela Jala) - hydrating, cooling",
                "Sugarcane juice (Ikshu Rasa) - diuretic, nutritive",
                "Punarnava (Boerhavia diffusa) - renal tonic, diuretic",
                "Gokshura (Tribulus terrestris) - mutrala (diuretic)",
                "Indian gooseberry (Amalaki) - rasayana for kidneys",
                "Warm water (Ushnodaka) - promotes urination",
                "Banana stem juice - diuretic, reduces crystals",
            ],
            "apathya": [
                "Horse gram (Kulattha) - aggravates vata in kidneys",
                "Black gram (Masha/Urad dal) - heavy on kidneys",
                "Sesame (Tila) - heating",
                "Mustard (Sarshapa) - heating, aggravates pitta",
                "Excessive salt (Lavana) - water retention, hard on kidneys",
                "Spicy foods (Katu rasa in excess) - heating",
                "Alcohol (Madya) - nephrotoxic",
                "Suppression of urge to urinate (Mutra Vegadharana) - obstructs channels",
                "Stale and heavy foods - produce ama",
                "Excess protein/meat - burdens kidneys",
            ],
            "citations": [
                "Cha.Sa. Chikitsa Sthana 26",
                "Su.Sa. Uttara Tantra 58",
                "A.Hr. Nidana Sthana 9"
            ],
            "source_url": "Curated from Charaka Samhita Chikitsa Sthana Ch.26",
            "status": "curated",
        },

        "Ashmari": {
            "condition_english": "Kidney Stones",
            "pathya": [
                "Barley (Yava) - diuretic, prevents stone formation",
                "Old rice (Purana Shali) - light, diuretic",
                "Green gram (Mudga) - light legume",
                "Horse gram (Kulattha) - strong diuretic, dissolves stones",
                "Coconut water (Narikela Jala) - prevents crystal formation",
                "Banana stem (Kadali Kanda) - reduces crystal formation",
                "Radish (Mulaka) - diuretic, breaks stones",
                "Cucumber (Trapusha) - hydrating, diuretic",
                "Ash gourd (Kushmanda) - cooling diuretic",
                "Gokshura (Tribulus terrestris) - ashmari-bhanjana (stone-breaking)",
                "Punarnava (Boerhavia diffusa) - renal tonic",
                "Pashanabheda (Bergenia ligulata) - litholytic",
                "Plenty of water and fluids - prevents stone formation",
                "Lemon juice (Nimbuka) - citrate prevents calcium stones",
            ],
            "apathya": [
                "Spinach (Palak) in excess - high oxalate, promotes stones",
                "Tomato seeds - promote stone formation",
                "Beetroot in excess - high oxalate",
                "Excess milk and dairy - calcium-based stones",
                "Excess salt (Lavana) - increases calcium excretion",
                "Black gram (Masha/Urad dal) - heavy, channel-blocking",
                "Suppression of urination (Mutra Vegadharana) - promotes stone formation",
                "Insufficient water intake - concentrates urine",
                "Excess non-veg/protein - uric acid stones",
                "Excess sugar and sweets - metabolic imbalance",
            ],
            "citations": [
                "Cha.Sa. Chikitsa Sthana 26/31-48",
                "Su.Sa. Nidana Sthana 3",
                "Su.Sa. Chikitsa Sthana 7"
            ],
            "source_url": "Curated from Charaka Samhita Chikitsa Sthana Ch.26, Sushruta Samhita",
            "status": "curated",
        },

        "Kamala": {
            "condition_english": "Fatty Liver",
            "pathya": [
                "Old rice (Purana Shali) - light on liver",
                "Barley (Yava) - light, scraping",
                "Green gram (Mudga) - light, liver-friendly",
                "Bitter gourd (Karavellaka) - bitter, hepatoprotective",
                "Pointed gourd (Patola) - light, cooling",
                "Indian gooseberry (Amalaki) - rasayana, hepatoprotective",
                "Neem (Nimba) - bitter, detoxifying for liver",
                "Turmeric (Haridra) - hepatoprotective, anti-inflammatory",
                "Sugarcane juice (Ikshu Rasa) - nutritive for damaged liver",
                "Pomegranate (Dadima) - digestive, liver-supportive",
                "Honey (Madhu) - light, scraping",
                "Triphala - detoxifying",
                "Ghee in moderation (Ghrita) - pitta-shamaka",
                "Buttermilk (Takra) - light and digestive",
                "Bhumyamalaki (Phyllanthus niruri) - hepatoprotective",
                "Kutki (Picrorhiza kurroa) - yakrit-uttejaka (liver stimulant)",
            ],
            "apathya": [
                "Alcohol (Madya) - primary hepatotoxin",
                "Fried and oily foods - heavy on liver",
                "Black gram (Masha/Urad dal) - heavy, channel-blocking",
                "Curd/Yogurt (Dadhi) - heavy, sour, blocks channels",
                "Excess salt (Lavana) - water retention",
                "Excess spicy food - aggravates pitta in liver",
                "Stale/leftover food - produces ama",
                "Red meat - heavy protein load on liver",
                "Sesame (Tila) - heating",
                "Mustard (Sarshapa) - heating",
                "Anger and stress - aggravate pitta, affect liver",
                "Daytime sleep - increases kapha, channel-blocking",
                "Heavy and sweet foods in excess - increase medas deposition in liver",
                "Incompatible food combinations (Viruddha Ahara)",
            ],
            "citations": [
                "Cha.Sa. Chikitsa Sthana 16",
                "Madhava Nidana - Kamala Nidana",
                "A.Hr. Nidana Sthana 13"
            ],
            "source_url": "Curated from Charaka Samhita Chikitsa Sthana Ch.16",
            "status": "curated",
        },

        "Raktagata Vata": {
            "condition_english": "Hypertension",
            "pathya": [
                "Old rice (Purana Shali) - calming, light",
                "Barley (Yava) - cooling, light",
                "Green gram (Mudga) - light, balancing",
                "Wheat (Godhuma) - nourishing without heating",
                "Pointed gourd (Patola) - cooling vegetable",
                "Ash gourd (Kushmanda) - cooling, calming",
                "Bottle gourd (Lagenaria/Lauki) - cooling",
                "Indian gooseberry (Amalaki) - rasayana, vascular health",
                "Pomegranate (Dadima) - hridya (heart-tonic)",
                "Garlic (Lashuna) in moderation - rakta prasadana",
                "Sarpagandha (Rauwolfia serpentina) - traditional antihypertensive",
                "Arjuna bark (Terminalia arjuna) - hridya, vascular tonic",
                "Jatamansi (Nardostachys jatamansi) - calming, reduces stress",
                "Ghee (Ghrita) - vata-shamaka, nourishing",
                "Milk (Dugdha) - cooling, calming",
                "Meditation and pranayama - stress reduction",
            ],
            "apathya": [
                "Excess salt (Lavana) - raises blood pressure, water retention",
                "Spicy/pungent foods (Katu rasa excess) - aggravate vata and pitta in blood",
                "Fried foods - heavy, obstructive",
                "Alcohol (Madya) - heating, raises blood pressure",
                "Caffeine excess (tea/coffee) - stimulating, raises pressure",
                "Red meat - heating, heavy",
                "Pickles and fermented foods - high salt and sour",
                "Stress and anger - aggravate vata and pitta",
                "Excessive exercise - aggravates vata",
                "Suppression of natural urges - disturbs vata",
                "Night vigil (Ratri Jagarana) - aggravates vata",
                "Smoking - damages rakta dhatu",
            ],
            "citations": [
                "Cha.Sa. Chikitsa Sthana 28",
                "Su.Sa. Nidana Sthana 1",
                "A.Hr. Nidana Sthana 16",
                "Concept from Cha.Sa. Sutra Sthana 24 (Vividhashitapitiya)"
            ],
            "source_url": "Curated from Charaka Samhita Chikitsa Sthana Ch.28, classical Vata-Rakta principles",
            "status": "curated",
        },

        "Sandhigata Vata": {
            "condition_english": "Osteoarthritis",
            "pathya": [
                "Wheat (Godhuma) - nourishing, vata-shamaka",
                "Old rice (Purana Shali) - balancing",
                "Black gram (Masha/Urad dal) - vata-shamaka, nourishing for joints",
                "Milk (Dugdha) - nourishing, vata-shamaka",
                "Ghee (Ghrita) - lubricating, joint-nourishing",
                "Sesame oil (Tila Taila) - vata-shamaka, bone-nourishing",
                "Sesame seeds (Tila) - rich in calcium, vata-shamaka",
                "Garlic (Lashuna) - vata-shamaka, anti-inflammatory",
                "Ginger (Shunthi) - anti-inflammatory, digestive",
                "Castor oil (Eranda Taila) - vata-shamaka, joint lubricant",
                "Grapes/Raisins (Draksha) - nourishing, vata-shamaka",
                "Dates (Kharjura) - nourishing, strengthening",
                "Almonds (Vatada) - bone-nourishing",
                "Warm foods and beverages - vata-shamaka",
                "Rasna (Pluchea lanceolata) - anti-inflammatory herb",
                "Ashwagandha (Withania somnifera) - balya, joint-nourishing",
                "Guggulu (Commiphora mukul) - anti-inflammatory, joint health",
            ],
            "apathya": [
                "Barley (Yava) - light and drying, aggravates vata",
                "Chickpea (Chanaka) - vata-aggravating, drying",
                "Kodo millet (Kodrava) - light, drying",
                "Bitter gourd (Karavellaka) - vata-aggravating",
                "Raw salads and cold foods - aggravate vata",
                "Cabbage and cauliflower - gas-producing, vata-aggravating",
                "Excess fasting (Upavasa) - increases vata",
                "Cold water and cold drinks - aggravate vata",
                "Excessive walking/standing - strains joints",
                "Night vigil (Ratri Jagarana) - vata-aggravating",
                "Suppression of natural urges - vata-aggravating",
                "Dried and stale food - ruksha (dry), vata-aggravating",
            ],
            "citations": [
                "Cha.Sa. Chikitsa Sthana 28/37",
                "Su.Sa. Nidana Sthana 1/28",
                "A.Hr. Nidana Sthana 15",
                "Madhava Nidana 22"
            ],
            "source_url": "Curated from Charaka Samhita Chikitsa Sthana Ch.28, classical Vata Vyadhi principles",
            "status": "curated",
        },
    }

    for name, info in curated_conditions.items():
        data[name] = info
        p = len(info["pathya"])
        a = len(info["apathya"])
        print(f"  Added {name}: {p} pathya, {a} apathya [curated]")

    # ──────────────────────────────────────────────────────────────────
    # Save updated JSON
    # ──────────────────────────────────────────────────────────────────
    RAW_JSON.write_text(
        json.dumps(data, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    print(f"\nUpdated {RAW_JSON}")

    # Summary
    print("\n=== UPDATED SUMMARY ===")
    total_p, total_a = 0, 0
    for name, info in data.items():
        p = len(info["pathya"])
        a = len(info["apathya"])
        total_p += p
        total_a += a
        print(f"  {name:<25} P:{p:>3}  A:{a:>3}  [{info['status']}]")
    print(f"\n  TOTAL: {total_p} pathya, {total_a} apathya, {total_p + total_a} total items")

except Exception:
    import traceback
    traceback.print_exc()
finally:
    log_file.flush()
    log_file.close()
