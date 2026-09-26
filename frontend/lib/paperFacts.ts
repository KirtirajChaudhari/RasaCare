// Single source of truth for every statistic shown in the UI.
// Values are pinned to the RasaCare research paper. Do not hardcode these numbers anywhere else.

export const PAPER_FACTS = {
    // Internal evaluation of generated diet plans. This is NOT clinical accuracy.
    dietPlanAgreementPct: 87.88,
    // Prakriti classifier. A different metric from dietPlanAgreementPct; never merge them.
    prakritiHoldoutPct: 85.6,
    prakritiCvPct: 86.74,
    herbCount: 12543,
    constraintHandlers: { medical: 22, surgical: 6 },
    constraintCoverage: { medicalCodes: 33, surgicalStates: 8 },
    kgRelationships: 4882,
    kgRelationTypes: ["PACIFIES", "AGGRAVATES", "IS_PATHYA_FOR", "IS_APATHYA_FOR", "TASTE_RULE", "HAS_TEMPLATE"],
    kgNodesApprox: 23756,
    prakritiQuestionnaireItems: 25,
    prakritiFeaturePipeline: [25, 29, 79],
    // Table II, normalised to sum to 1.0. Age and Ritucharya modulation are applied afterwards.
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
    dietPlanAgreement: `${PAPER_FACTS.dietPlanAgreementPct}%`,
    dietPlanAgreementLong: `${PAPER_FACTS.dietPlanAgreementPct}% diet-plan agreement on internal evaluation`,
    herbs: n(PAPER_FACTS.herbCount),
    constraintHandlers: `${PAPER_FACTS.constraintHandlers.medical} + ${PAPER_FACTS.constraintHandlers.surgical}`,
    constraintHandlersLong:
        `${PAPER_FACTS.constraintHandlers.medical} medical + ${PAPER_FACTS.constraintHandlers.surgical} surgical constraint handlers`,
    kgRelationships: n(PAPER_FACTS.kgRelationships),
} as const;
