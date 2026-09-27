// E2: structured medical and surgical history forms are reachable from the patient profile.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { join, dirname } from "node:path";
import { fileURLToPath } from "node:url";

const ROOT = join(dirname(fileURLToPath(import.meta.url)), "..");
const profile = readFileSync(join(ROOT, "components/features/PatientProfile.tsx"), "utf8");

test("E2: history panels are mounted on the profile view", () => {
    assert.match(profile, /<MedicalHistoryPanel patientId=\{patient\.id\} \/>/);
    assert.match(profile, /<SurgicalHistoryPanel patientId=\{patient\.id\} \/>/);
    assert.match(profile, /not yet part of plan\s+generation/);
});
