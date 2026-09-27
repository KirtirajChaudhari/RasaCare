// How the Prakriti result is labelled (AUDIT.md B2). The backend can let the questionnaire tally
// override XGBoost (prakriti_service._reconcile); when it does, confidence_score is the tally share,
// not a model probability, and the UI must say so.

type Prediction = {
    probabilities?: Record<string, number>;
    decision_source?: "rule_engine_dominant" | "ml_ambiguous_rules" | "ml_only";
    inference_mode?: string;
    ml_raw_prediction?: string | null;
};

export const TALLY_LABEL = "Questionnaire tally (not model output)";

/** Calibrated class probabilities from the model, highest first, as whole percentages. */
export function modelProbabilities(p: Prediction): { label: string; pct: number }[] {
    return Object.entries(p.probabilities ?? {})
        .map(([label, v]) => ({ label, pct: Math.round(v * 100) }))
        .sort((a, b) => b.pct - a.pct);
}

/** What the headline percentage actually is. */
export function headlineMeasure(p: Prediction): string {
    if (p.decision_source === "rule_engine_dominant") return "questionnaire tally share";
    return p.inference_mode === "heuristic" ? "heuristic score (model file not loaded)" : "calibrated model probability";
}

export function decisionSourceText(p: Prediction): string {
    switch (p.decision_source) {
        case "rule_engine_dominant":
            return "Decided by the questionnaire tally (one dosha ≥ 55% of answers); the model result is shown for reference.";
        case "ml_ambiguous_rules":
            return "Decided by the XGBoost model (the questionnaire tally was mixed).";
        case "ml_only":
            return "Decided by the XGBoost model.";
        default:
            return "";
    }
}
