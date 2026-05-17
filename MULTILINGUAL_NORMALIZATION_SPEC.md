# MULTILINGUAL NORMALIZATION SPEC — RasaCare
**Version:** 1.0.0  
**Status:** Implementation Grade  
**Date:** 2026-05-16  
**Grounded in:** `backend/app/services/kg_service.py:122`, `backend/scripts/init_kg.py`, `DevDataset/.../llm_extracted_output/joshi_pathya_apathya.csv`, `CANONICAL_ENTITY_SCHEMA.md`

---

## 1. Problem Statement

The current KG lookup at `kg_service.py:122` is:
```python
WHERE toLower(f.name) = toLower($food)
```
This produces ~90% miss rate because:
- Runtime food names come from USDA (`"ghee, clarified butter"`)
- KG nodes were seeded with classical names (`"Ghee"`, `"Go Ghrita"`)
- Dr. Joshi's Marathi PDFs use Marathi names (`"तूप"` / `"tup"` for ghee)
- LLM-extracted outputs in `joshi_pathya_apathya.csv` contain both English and Marathi columns

This spec defines the normalization pipeline that makes all surface forms resolvable to a single canonical entity.

---

## 2. Language Scope

| Language | BCP-47 | Script | Scope in RasaCare |
|---|---|---|---|
| English | `en` | Latin | USDA names; scientific names; production API |
| Sanskrit | `sa` | Devanagari + IAST transliteration | Classical text citations; Rasa/Virya/Guna names |
| Hindi | `hi` | Devanagari | Patient-facing names; common ingredient names |
| Marathi | `mr` | Devanagari | Dr. Joshi PDF extractions; `joshi_pathya_apathya.csv` |
| Scientific Latin | `la-sci` | Latin | Botanical/binomial names for herbs |

**Canonical language policy per entity type:**
- `Food` canonical_name: English lowercase (USDA/INDB form)
- `Herb` canonical_name: Sanskrit IAST lowercase (Ayurvedic primary identity)
- `Disease` canonical_name: English lowercase (ICD-10 label)
- Controlled vocab (Rasa/Dosha/Virya/Guna): Sanskrit IAST lowercase

---

## 3. Normalization Algorithm

### 3.1 Core Normalization Function (`backend/canonicalization/normalizer.py`)

All name inputs MUST pass through this function before any registry lookup or entity creation:

```python
import unicodedata
import re

def normalize_name(raw: str) -> str:
    """
    Canonical name normalization for alias registry lookups.
    Produces lowercase, ASCII, diacritic-stripped, whitespace-normalized string.
    """
    if not raw or not raw.strip():
        raise ValueError("Empty name cannot be normalized")
    
    # Step 1: lowercase
    s = raw.strip().lower()
    
    # Step 2: Unicode NFD decomposition — separates base chars from diacritics
    s = unicodedata.normalize("NFD", s)
    
    # Step 3: Strip combining characters (diacritics, accent marks, Devanagari vowel signs)
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    
    # Step 4: Encode ASCII, drop non-ASCII (Devanagari chars become empty)
    s = s.encode("ascii", errors="ignore").decode("ascii")
    
    # Step 5: Collapse internal whitespace, strip edges
    s = re.sub(r"\s+", " ", s).strip()
    
    # Step 6: Remove parenthetical annotations: "ghee (clarified butter)" → "ghee"
    s = re.sub(r"\s*\([^)]*\)", "", s).strip()
    
    # Step 7: Normalize punctuation — remove trailing comma/period
    s = re.sub(r"[,\.]+$", "", s).strip()
    
    return s
```

**Examples:**

| Input | Output |
|---|---|
| `"Ghee, Clarified Butter"` | `"ghee, clarified butter"` |
| `"Āmalakī"` | `"amalaki"` |
| `"ashvagandha"` | `"ashvagandha"` |
| `"Aswagandha"` | `"aswagandha"` |
| `"तूप"` (Devanagari) | `""` (Devanagari stripped; must use IAST alias instead) |
| `"Mudga (mung bean)"` | `"mudga"` |
| `"ghee (Go Ghrita)."` | `"ghee"` |
| `"Vigna radiata"` | `"vigna radiata"` |

**Note on Devanagari:** Devanagari script characters are dropped by Step 4 (non-ASCII). Devanagari input MUST be transliterated to IAST or Latin before normalization. The `joshi_pathya_apathya.csv` Marathi name column feeds a separate transliteration pipeline (Section 6) before normalization.

### 3.2 Transliteration Standards

**Sanskrit:** IAST (International Alphabet of Sanskrit Transliteration) is the canonical standard.

| Devanagari | IAST | Normalized |
|---|---|---|
| आ | ā | a |
| ई | ī | i |
| ऊ | ū | u |
| ऋ | ṛ | r |
| ण | ṇ | n |
| ट | ṭ | t |
| ष | ṣ | s |
| श | ś | s |

**Hindi/Marathi:** ISO 15919 transliteration standard. Common food-relevant mappings:

| Devanagari | ISO 15919 | Normalized |
|---|---|---|
| ट | ṭ | t |
| ड | ḍ | d |
| ण | ṇ | n |
| ष | ṣ | s |
| ळ | ḷ | l |
| ं (anusvara) | ṁ | m |

For implementation, use the `indic-transliteration` Python library (already in ecosystem) or a custom lookup table.

---

## 4. Controlled Vocabulary Normalization

These values appear across datasets in multiple spellings and MUST be normalized to exactly these forms before any comparison or storage.

### 4.1 Dosha

| Canonical | Accepted Variants |
|---|---|
| `vata` | `Vata`, `Vaata`, `Vāta`, `वात` |
| `pitta` | `Pitta`, `Pita`, `Pitta`, `Pittā`, `पित्त` |
| `kapha` | `Kapha`, `Kafa`, `कफ` |

### 4.2 Rasa (Taste)

| Canonical | Accepted Variants |
|---|---|
| `madhura` | `Madhura`, `sweet`, `Sweet`, `Madhur`, `मधुर` |
| `amla` | `Amla`, `sour`, `Sour`, `Aml`, `अम्ल` |
| `lavana` | `Lavana`, `salty`, `salt`, `Lavan`, `लवण` |
| `katu` | `Katu`, `pungent`, `Pungent`, `Katu`, `कटु` |
| `tikta` | `Tikta`, `bitter`, `Bitter`, `Tikt`, `तिक्त` |
| `kashaya` | `Kashaya`, `astringent`, `Astringent`, `Kashay`, `कषाय` |

### 4.3 Virya (Potency)

| Canonical | Accepted Variants |
|---|---|
| `ushna` | `Ushna`, `hot`, `heating`, `Hot`, `Ushṇa`, `उष्ण` |
| `sheeta` | `Sheeta`, `Shita`, `cool`, `cooling`, `Cold`, `cold`, `Śīta`, `शीत` |

### 4.4 Vipaka (Post-Digestive Effect)

| Canonical | Accepted Variants |
|---|---|
| `madhura` | same as Rasa madhura variants |
| `amla` | same as Rasa amla variants |
| `katu` | same as Rasa katu variants |

### 4.5 Key Guna Variants

| Canonical | Accepted Variants |
|---|---|
| `guru` | `Guru`, `heavy`, `Heavy` |
| `laghu` | `Laghu`, `light`, `Light` |
| `snigdha` | `Snigdha`, `unctuous`, `oily`, `Oleaginous` |
| `ruksha` | `Ruksha`, `dry`, `Dry`, `rough` |
| `ushna` | `Ushna` (guna context), `hot` |
| `sheeta` | `Sheeta` (guna context), `cold`, `cool` |
| `tikshna` | `Tikshna`, `Tikshna`, `sharp`, `Sharp` |
| `manda` | `Manda`, `slow`, `dull` |

---

## 5. Food Name Alias Table (Priority Alias Sets)

These alias sets MUST be pre-seeded in the canonical alias registry (`seed_alias_registry.py`). They cover the highest-frequency entity resolution failures identified in the audit.

| Canonical Name | English Variants | USDA Form | Sanskrit/IAST | Hindi/Marathi | Scientific |
|---|---|---|---|---|---|
| `ghee` | clarified butter, desi ghee | ghee, clarified butter | ghrita, navanita, go ghrita | tup (Mr: तूप), ghee | — |
| `mung bean` | moong, green gram, split moong | mung beans mature seeds | mudga | moong dal, moong dhal | Vigna radiata |
| `amla` | indian gooseberry, amalaki | — | amalaki, amlaki, dhatri | amla, anvala | Emblica officinalis, Phyllanthus emblica |
| `ashwagandha` | winter cherry, indian ginseng, withania | — | ashvagandha | asgandh | Withania somnifera |
| `turmeric` | haldi, indian saffron | turmeric, spices turmeric ground | haridra, harita | haldi | Curcuma longa |
| `ginger` | adrak, saunth | ginger raw, ginger ground | shunthi (dry), ardraka (fresh) | adrak (fresh), sunthi/sunth (dry) | Zingiber officinale |
| `sesame` | til, gingelly | seeds sesame whole dried | tila | til, tilache | Sesamum indicum |
| `bitter gourd` | bitter melon, karela | bitter melon raw | karavella | karela (Hi), karle (Mr) | Momordica charantia |
| `pomegranate` | anar, anardana (dried seeds) | pomegranates raw | dadim, dadima | anar | Punica granatum |
| `rice` | chawal, white rice, basmati | rice white long-grain raw | shali, vrihi | chawal, bhat | Oryza sativa |
| `milk` | cow milk, doodh | milk whole fluid | dugdha, ksheera | doodh, dudh | — |
| `honey` | madhu, bee honey | honey | madhu | shahad, mahu | — |
| `coconut oil` | nariyal tel | oil coconut | narikela taila | nariyal tel, khobre tel | — |
| `sesame oil` | til oil, gingelly oil | oil sesame salad or cooking | tila taila | til tel | — |
| `black pepper` | kali mirch, pippali (long pepper is different) | spices pepper black | maricha | kali mirch | Piper nigrum |
| `triphala` | three fruits formula | — | triphala, trivikrama | triphala | (compound: amla + haritaki + bibhitaki) |
| `fenugreek` | methi | seeds fenugreek | methika | methi | Trigonella foenum-graecum |
| `coriander` | dhania, cilantro | coriander leaf raw, spices coriander seed | dhanyaka | dhania, kothimbir (Mr) | Coriandrum sativum |
| `cumin` | jeera | spices cumin seed | jiraka | jeera, jire (Mr) | Cuminum cyminum |
| `lentil` | masoor dal, red lentil | lentils raw | masura | masoor dal | Lens culinaris |
| `chickpea` | chana, garbanzo | chickpeas all types mature raw | chanaka | chana | Cicer arietinum |

---

## 6. Marathi PDF Recovery Pipeline

The `DevDataset/.../llm_extracted_output/joshi_pathya_apathya.csv` file (2,036 rows) contains a `marathi_name` column that is currently unused in production. This pipeline integrates it into the alias registry.

### 6.1 CSV Schema

```
food_name, marathi_name, classification, condition, category, source, source_page, confidence
```

- `food_name`: English/transliterated name
- `marathi_name`: Marathi Devanagari name (e.g., `"तांदूळ"` for rice, `"तूप"` for ghee)
- `classification`: `"pathya"` or `"apathya"`
- `confidence`: LLM extraction confidence (0.0–1.0)

### 6.2 Transliteration Step

```python
from indic_transliteration import sanscript
from indic_transliteration.sanscript import transliterate

def devanagari_to_iast(marathi_name: str) -> str:
    """Transliterate Marathi Devanagari to IAST."""
    if not marathi_name or marathi_name.strip() == "":
        return None
    try:
        iast = transliterate(marathi_name, sanscript.DEVANAGARI, sanscript.IAST)
        return normalize_name(iast)
    except Exception:
        return None  # Log failure; do not block ingestion
```

### 6.3 Integration Flow

```
For each row in joshi_pathya_apathya.csv:

1. english_key = normalize_name(row.food_name)
2. marathi_normalized = devanagari_to_iast(row.marathi_name)

3. canonical_id = registry.get_by_alias(english_key)
   OR registry.get_by_alias(marathi_normalized)

4. IF canonical_id found:
     IF marathi_normalized is not None:
         registry.register_alias(canonical_id, marathi_normalized)
         registry.register_alias(canonical_id, marathi_normalized + "_mr")
   ELSE:
     LOG: "UNMATCHED: {row.food_name} — create canonical entity or flag for review"
     # DO NOT auto-create for low-confidence rows (confidence < 0.5)

5. Write pathya/apathya rule to dosha_food_rules_v2.csv or pathya_apathya_rules.csv
   with source_tier = 2, evidence_level = "expert_clinical", confidence = row.confidence * 0.9
   (LLM extraction penalty of -0.10 applied to Dr. Joshi source base of 0.75)
```

### 6.4 Expected Output

- ~1,800 of 2,036 rows matched to existing canonical entities (via English form)
- ~150 new Marathi aliases registered
- ~80 unmatched rows flagged for manual entity creation
- Full corpus integrated into `pathya_apathya_rules.csv` (replaces current 77-row file)

---

## 7. Alias Registry Integration in KG Lookup

Replace the current `kg_service.py:122` lookup pattern with alias-registry-aware query.

### 7.1 Current (broken) pattern

```python
# kg_service.py:122
result = self._query(
    "MATCH (f:Food) WHERE toLower(f.name) = toLower($food) ...",
    food=food_name
)
```

### 7.2 V2 pattern (two-step lookup)

```python
def score_food(self, food_name: str, dosha: str) -> float:
    # Step 1: Normalize input
    normalized = normalize_name(food_name)
    
    # Step 2: Resolve canonical_id via alias registry
    canonical_id = self._alias_registry.get_by_alias(normalized)
    
    if canonical_id is None:
        # Fallback: fuzzy search within Neo4j aliases array
        canonical_id = self._fuzzy_kg_lookup(normalized)
    
    if canonical_id is None:
        return 0.0
    
    # Step 3: Score using canonical_id (exact match, no string comparison)
    result = self._query("""
        MATCH (f:Entity:Food {canonical_id: $cid})
        MATCH (f)-[r:PACIFIES|AGGRAVATES|NEUTRAL_FOR]->(d:Entity:Dosha {canonical_name: $dosha})
        WHERE r.disputed = false AND r.confidence >= 0.30
        RETURN type(r) AS effect, r.confidence AS confidence
        ORDER BY r.confidence DESC LIMIT 1
    """, cid=canonical_id, dosha=dosha.lower())
    
    ...

def _fuzzy_kg_lookup(self, normalized: str) -> str | None:
    """Fallback: search aliases array in Neo4j for fuzzy match."""
    result = self._query("""
        MATCH (e:Entity)
        WHERE ANY(alias IN e.aliases WHERE alias CONTAINS $partial OR $partial CONTAINS alias)
        RETURN e.canonical_id LIMIT 1
    """, partial=normalized)
    return result[0]["canonical_id"] if result else None
```

---

## 8. Validation Rules

### 8.1 Round-Trip Validation

For each canonical entity, verify:
```python
# Normalize each alias and confirm it maps back to the correct canonical_id
for entity in registry.get_all():
    for alias in entity.aliases:
        normalized = normalize_name(alias)
        resolved_id = registry.get_by_alias(normalized)
        assert resolved_id == entity.canonical_id, \
            f"Round-trip failure: alias '{alias}' → '{normalized}' → '{resolved_id}' (expected '{entity.canonical_id}')"
```

### 8.2 Uniqueness Validation

```sql
-- No two canonical entities share an alias
SELECT alias_normalized, COUNT(DISTINCT canonical_id) AS cnt
FROM canonical_aliases
GROUP BY alias_normalized
HAVING cnt > 1
-- Expected: empty result
```

### 8.3 Coverage Validation

After integrating the Joshi corpus, verify improvement in KG hit rate:

```python
# Run against test set of 500 food names from runtime diet generation logs
hit_count = sum(1 for name in test_food_names if registry.get_by_alias(normalize_name(name)))
hit_rate = hit_count / len(test_food_names)
assert hit_rate >= 0.70, f"KG alias coverage {hit_rate:.1%} below 70% target"
# V1 baseline was ~10%; target after this spec is implemented: ≥70%
```
