// Single source of truth for every paper figure shown in the UI.
// Values are pinned to the RasaCare ICCCMLA 2026 paper. Do not hardcode these numbers anywhere else;
// anything the app can count itself (herbs, recipes) comes from GET /stats/counts instead.

export const PAPER_FACTS = {
    // Table IV: internal 16-profile evaluation harness. NOT clinical validation.
    dietPlanAccuracyPct: 87.88,
    dietEvalProfiles: 16,
    // Prakriti classifier (Model A). A different metric from dietPlanAccuracyPct; never merge them.
    prakritiHoldoutPct: 85.6,
    prakritiHoldoutSamples: 1000,
    prakritiCvPct: 86.74,
    // Knowledge graph (Section IV-C).
    kgHerbNodes: 12543,
    kgRelationships: 4882,
    kgRelationTypes: ["PACIFIES", "AGGRAVATES", "IS_PATHYA_FOR", "IS_APATHYA_FOR", "TASTE_RULE", "HAS_TEMPLATE"],
    kgNodes: 23756,
    // Clinical-constraint engine (Section IV-B). Implemented, but not called by /diet/generate (AUDIT.md E2).
    constraintHandlers: { medical: 22, surgical: 6 },
    constraintCoverage: { medicalCodes: 33, surgicalStates: 8 },
    // Paper says 25 items; the code asks 20 (AUDIT.md B1). Not shown in the UI.
    prakritiQuestionnaireItems: 25,
    prakritiFeaturePipeline: [25, 29, 79],
    // Table II.
    signalWeights: {
        ml: 0.48,
        doshaRule: 0.12,
        kg: 0.10,
        tasteDosha: 0.08,
        nutrient: 0.08,
        pathyaApathya: 0.08,
        viruddha: 0.06,
    },
} as const;

const n = (v: number) => v.toLocaleString("en-US");

export const PAPER_LABELS = {
    dietPlanAccuracy: `${PAPER_FACTS.dietPlanAccuracyPct}%`,
    dietPlanAccuracyLong:
        `${PAPER_FACTS.dietPlanAccuracyPct}% diet-plan accuracy (internal ${PAPER_FACTS.dietEvalProfiles}-profile evaluation)`,
    prakritiAccuracy: `${PAPER_FACTS.prakritiHoldoutPct}%`,
    prakritiAccuracyLong: `${PAPER_FACTS.prakritiHoldoutPct}% Prakriti classifier accuracy (holdout)`,
    kgHerbNodes: n(PAPER_FACTS.kgHerbNodes),
    kgRelationships: n(PAPER_FACTS.kgRelationships),
    mlWeightPct: `${Math.round(PAPER_FACTS.signalWeights.ml * 100)}%`,
    constraintHandlers: `${PAPER_FACTS.constraintHandlers.medical} + ${PAPER_FACTS.constraintHandlers.surgical}`,
} as const;

/** A live count from the API, or an em dash while unknown. Never a fallback number. */
export const liveCount = (v: number | null | undefined) => (v == null ? "—" : n(v));
