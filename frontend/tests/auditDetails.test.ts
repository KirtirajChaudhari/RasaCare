// F4: audit rows show key fields; raw JSON only behind an expander.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { join, dirname } from "node:path";
import { fileURLToPath } from "node:url";
import { auditSummary } from "../lib/auditDetails.ts";

const ROOT = join(dirname(fileURLToPath(import.meta.url)), "..");

test("key fields are extracted and labelled", () => {
    const s = auditSummary({
        patient_id: "0b6f7d2e-1111-2222-3333-444455556666",
        patient_code: "RC-482917",
        diet_plan_id: "9a1c2b3d-aaaa-bbbb-cccc-ddddeeeeffff",
        version_number: "v2",
        kg_overrides: 1,
        viruddha_overrides: 0,
        overrides: [{ kind: "kg", index: 0, warning: "x", rationale: "Tolerated in small amounts" }],
    });
    assert.deepEqual(s, [
        { label: "Patient", value: "RC-482917" },
        { label: "Plan", value: "9a1c2b3d…" },
        { label: "Version", value: "v2" },
        { label: "KG overrides", value: "1" },
        { label: "Viruddha overrides", value: "0" },
        { label: "Rationale", value: "Tolerated in small amounts" },
    ]);
    assert.deepEqual(auditSummary(null), []);
});

test("page no longer dumps JSON inline", () => {
    const page = readFileSync(join(ROOT, "app/doctor/audit/page.tsx"), "utf8");
    assert.doesNotMatch(page, /\{log\.details \? JSON\.stringify\(log\.details\) :/);
    assert.match(page, /<summary[^>]*>raw<\/summary>/);
});
