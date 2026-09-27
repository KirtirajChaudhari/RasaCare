// B2: the tally is labelled as a tally; the headline number says what it measures.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { join, dirname } from "node:path";
import { fileURLToPath } from "node:url";
import { TALLY_LABEL, decisionSourceText, headlineMeasure, modelProbabilities } from "../lib/prakritiDisplay.ts";

const ROOT = join(dirname(fileURLToPath(import.meta.url)), "..");

test("tally-decided results are not called model confidence", () => {
    assert.equal(headlineMeasure({ decision_source: "rule_engine_dominant", inference_mode: "model" }), "questionnaire tally share");
    assert.equal(headlineMeasure({ decision_source: "ml_ambiguous_rules", inference_mode: "model" }), "calibrated model probability");
    assert.match(headlineMeasure({ decision_source: "ml_only", inference_mode: "heuristic" }), /heuristic/);
    assert.match(decisionSourceText({ decision_source: "rule_engine_dominant" }), /questionnaire tally/);
});

test("model probabilities are shown per class, highest first", () => {
    assert.deepEqual(modelProbabilities({ probabilities: { Vata: 0.1, Pitta: 0.62, Kapha: 0.28 } }), [
        { label: "Pitta", pct: 62 }, { label: "Kapha", pct: 28 }, { label: "Vata", pct: 10 },
    ]);
    assert.deepEqual(modelProbabilities({}), []);
});

test("questionnaire boxes carry the tally label", () => {
    assert.equal(TALLY_LABEL, "Questionnaire tally (not model output)");
    const q = readFileSync(join(ROOT, "components/PrakritiQuestionnaire.tsx"), "utf8");
    assert.match(q, /\{TALLY_LABEL\}/);
    assert.doesNotMatch(q, />(Vata|Pitta|Kapha) Score</);
    assert.doesNotMatch(readFileSync(join(ROOT, "components/features/PatientProfile.tsx"), "utf8"), /This is the clinical assessment/);
});
