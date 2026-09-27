# Chapter 1: Introduction

## 1.1 Overview

Ayurveda, the indigenous Indian system of medicine codified in the
Charaka Samhita and Sushruta Samhita, prescribes treatment in terms of
an individual's *prakriti* (innate constitution), *vikriti* (current
imbalance), the six *rasas* (tastes) and the trinity of *doshas* —
Vata, Pitta and Kapha. Of all therapeutic vehicles in this tradition,
*ahara* (diet) is considered the first medicine. In modern practice,
however, a qualified Ayurvedic physician routinely spends twenty to
thirty minutes hand-crafting a single day's diet chart for one patient
— cross-referencing classical *pathya–apathya* tables, *viruddha-ahara*
contraindications, seasonal *ritucharya* rules and the patient's
biochemistry. The process is slow, difficult to audit, and does not
scale to the volume of patients seen in a typical OPD.

**RasaCare** is a clinically-oriented decision-support platform that
generates a personalised, explainable Ayurvedic diet prescription in
under two seconds, while preserving the practitioner's authority to
override any recommendation. It is built around a **seven-signal**
hybrid scoring engine that fuses, in the proportions verified in
`backend/app/services/diet/scorer.py`:

| # | Signal               | Weight |
|---|----------------------|--------|
| 1 | XGBoost ML model     | 0.48   |
| 2 | Classical dosha rule | 0.12   |
| 3 | Neo4j knowledge graph| 0.10   |
| 4 | Taste–dosha matrix   | 0.08   |
| 5 | Nutrient alignment   | 0.08   |
| 6 | Pathya–apathya filter| 0.08   |
| 7 | Viruddha-ahara check | 0.06   |

Every recommendation is traceable to the seven numerical signals that
produced it, and every clinical action is written to an immutable
audit trail.

## 1.2 Motivation

Three concurrent observations motivate this work:

1. **Clinical bottleneck.** Field interviews with practising Ayurvedic
   physicians indicate that diet-chart preparation is the single
   largest non-billable time-cost in their practice. Reducing this
   from approximately thirty minutes to a few seconds, *without*
   removing clinical judgement, directly improves throughput and
   patient experience.

2. **Knowledge fragmentation.** Authoritative Ayurvedic dietary
   knowledge is spread across classical Sanskrit texts, modern
   monographs (notably Dr. Subhash Ranade and Dr. Sunil Joshi),
   regional cookbooks and the Indian Nutrient Databank. No single
   queryable resource exists that a physician — or a software system
   — can interrogate in real time.

3. **Explainability gap in health AI.** Most contemporary dietary
   recommender systems are end-to-end neural networks whose outputs
   cannot be explained to a regulator, a physician, or a patient. In a
   clinical context, an unexplainable recommendation is an unusable
   recommendation. A hybrid architecture that exposes the contribution
   of each signal to each food makes the system auditable by design.

## 1.3 Problem Statement

> *To design and implement a clinically-deployable software platform
> that, given a patient's prakriti, age, disease conditions, allergies
> and the current season, generates a complete day's Ayurvedic diet
> chart that is consistent with classical doctrine, supported by
> empirical nutrient data, free of known viruddha-ahara
> contraindications, and fully traceable to the rules and data sources
> that produced each individual food choice.*

The problem decomposes into five sub-problems:

| #  | Sub-problem                                                  | Addressed in   |
|----|--------------------------------------------------------------|----------------|
| P1 | Encoding classical pathya–apathya rules from primary sources | KG layer (Ch.4)|
| P2 | Learning a continuous food-suitability score from sparse, noisy guideline data | XGBoost model (Ch. 5) |
| P3 | Composing seven heterogeneous signals into a single, calibrated rank | Scoring engine (Ch. 5) |
| P4 | Producing a meal plan that meets structural constraints (breakfast / lunch / dinner / snacks, macronutrient floors) | Optimiser (Ch. 6) |
| P5 | Persisting every input, signal and override for clinical audit | Postgres + audit middleware (Ch. 6) |

## 1.4 Objectives

The project sets the following measurable objectives, each tied to a
verifiable artifact:

1. **Build a hybrid scoring engine** in which the machine-learning
   component carries no less than 45 % of the composite weight, and
   the remaining weight is distributed across six rule-, graph- and
   nutrition-based components. *Verified at 0.48 ML weight in
   `scorer.py:84-92`.*

2. **Populate a Neo4j AuraDB knowledge graph** with classical
   relationships derived from the Charaka Samhita, Sushruta Samhita
   and Dr. Joshi's disease guidelines. As of the build snapshot used
   in this report the graph contains **4,882 validated relationships
   across six edge types** (PACIFIES 2,893; AGGRAVATES 1,427;
   IS_PATHYA_FOR 369; IS_APATHYA_FOR 166; TASTE_RULE 18;
   HAS_TEMPLATE 9), connecting **2,126 entity nodes** (2,093 foods,
   13 conditions, 9 diet templates, 6 tastes, 3 doshas, 2 herbs). An
   additional 21,630 nodes — predominantly the herb catalogue
   ingested from external corpora — are presently unconnected and
   reserved for the Phase-2 herb-relationship build.

3. **Train an XGBoost regressor** on a curated dataset of 581 real
   food–condition pairs encoded from **six Dr. Joshi disease
   guidelines** (diabetes, skin disorders, joint pain, respiratory
   disorders, women's health and *amavata*), and integrate its score
   as the dominant signal in the engine.

4. **Achieve an overall diet-plan accuracy of not less than 80 %** on
   the standing 16-profile evaluation harness, with 100 %
   meal-structure compliance. *Verified at 87.88 % overall (success
   100 %, confidence 77.2 %, plan-quality 79.9 %, food-selection
   97.3 %, meal-structure 100 %) in
   `diet_model_evaluation_20260522_160652.json`.*

5. **Achieve a Prakriti-classifier accuracy of not less than 80 %.**
   *Verified at 85.6 % holdout and 86.74 % five-fold cross-validation
   mean in `models/prakriti_metrics.json`.*

6. **Deliver a Next.js clinician dashboard** supporting login, patient
   intake, diet generation, per-food signal inspection, manual
   override and a printable PDF prescription.

7. **Guarantee that every clinical action** — generation, override,
   prescription issue — is written to an immutable audit log keyed by
   doctor, patient and timestamp.

## 1.5 Scope and Limitations

**In scope.**
The system covers single-day diet prescriptions for adult patients
(age ≥ 18). The clinical-constraint engine
(`backend/app/services/diet/clinical_constraints.py`) provides
dedicated handlers for **22 medical conditions** — diabetes,
prediabetes, hypertension, CKD, gout, hypo- and hyperthyroidism,
PCOS, obesity, NAFLD, *amavata*, hyperlipidaemia, IBS, celiac
disease, kidney stones, gallstones, heart failure, CAD, liver
cirrhosis, anaemia, osteoporosis and gastritis — together with six
surgical histories (cholecystectomy, bariatric, nephrectomy, cardiac
surgery, GI resection, thyroidectomy). These determine hard food
exclusions and per-nutrient daily caps before any Ayurvedic scoring
runs.

A separate, smaller set of **six diseases** — diabetes, skin
disorders, joint pain, respiratory disorders, women's health
complaints and *amavata* — drives the supervised training data for
the XGBoost model. The two condition-sets serve different layers of
the pipeline and are deliberately distinct: the 22 condition handlers
are the *safety* layer; the six Joshi-guideline diseases are the
*learning* layer.

Indian foods drawn from the USDA database, the Indian Nutrient
Databank and the AyurGenixAI corpus form the candidate set.

**Out of scope.**
Paediatric dosing, herbal-formulation prescription, *panchakarma*
scheduling, multi-day longitudinal plans, and any form of automatic
*pulse* (nadi) reading. The system is a *decision-support* tool; the
attending physician retains and exercises final authority on every
prescription.

## 1.6 Organization of the Report

The remainder of this report is organised as follows.

- **Chapter 2 — Literature Survey** reviews prior work on
  computational Ayurveda, hybrid rule–ML recommender systems, food
  knowledge graphs and clinical decision-support evaluation.
- **Chapter 3 — System Requirements and Methodology** sets out
  functional and non-functional requirements, the development
  methodology, and the dataset inventory.
- **Chapter 4 — System Design** presents the three-tier architecture
  (Next.js client, FastAPI service, PostgreSQL + Neo4j storage) with
  flow diagrams, the canonical entity schema, and the knowledge-graph
  ontology.
- **Chapter 5 — Algorithms and Modelling** derives the seven-signal
  composite score, the XGBoost feature set, and the meal-structure
  optimisation formulation.
- **Chapter 6 — Implementation** walks through the diet-generation
  pipeline end-to-end: candidate filtering, the seven-signal scorer,
  the optimiser, the presentation layer, the audit middleware and the
  React clinician dashboard.
- **Chapter 7 — Testing** describes the unit, integration and
  evaluation-harness test suites, and the clinical-safety regression
  tests.
- **Chapter 8 — Result** reports the verified figures of this build —
  87.88 % overall diet accuracy, 85.6 % / 86.74 % Prakriti classifier
  accuracy, per-component score distributions, and the knowledge-graph
  coverage analysis.
- **Chapter 9 — Conclusion and Future Scope** summarises the
  contribution, acknowledges remaining limitations — chief among them
  the unconnected herb catalogue and the absence of paediatric and
  multi-day support — and outlines the road-map for Phase 2.

The appendices contain the full canonical entity schema, the
viruddha-ahara pair list, sample generated prescriptions and the
deployment runbook.
