// A5: the conditions step is the Pathya–Apathya protocol selector, not the 33-code constraint engine.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { join, dirname } from "node:path";
import { fileURLToPath } from "node:url";

const ROOT = join(dirname(fileURLToPath(import.meta.url)), "..");
const read = (p: string) => readFileSync(join(ROOT, p), "utf8");

test("conditions step is titled as Pathya–Apathya protocols", () => {
    const step = read("components/features/MedicalConditionsStep.tsx");
    assert.match(step, />Pathya–Apathya protocols</);
    assert.match(step, /not the 33 medical condition codes/);
    assert.doesNotMatch(step, />Medical Conditions</);
    assert.doesNotMatch(read("components/features/PatientProfile.tsx"), />Medical Conditions</);
});
