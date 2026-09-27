// Diet-planner copy and display rules (AUDIT.md A4, C-series).
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { join, dirname } from "node:path";
import { fileURLToPath } from "node:url";

const ROOT = join(dirname(fileURLToPath(import.meta.url)), "..");
const planner = readFileSync(join(ROOT, "components/features/DietGenerator.tsx"), "utf8");

test("A4: pipeline sentence names the ML scorer and does not claim 'fully based on' rules", () => {
    assert.doesNotMatch(planner, /fully based on/i);
    const m = planner.match(/PIPELINE_DESCRIPTION =\s*"([^"]+)"/);
    assert.ok(m, "PIPELINE_DESCRIPTION defined");
    for (const part of ["Pathya–Apathya pre-filter", "rule engines", "seven-signal composite score", "ML model 48%"]) {
        assert.ok(m![1].includes(part), part);
    }
});
