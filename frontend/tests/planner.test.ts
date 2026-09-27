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

test("C4: KG plan check is named as a signal mean and reports soft-fail", () => {
    assert.match(planner, /KG signal mean \(raw, −1…\+1\)/);
    assert.doesNotMatch(planner, /KG Score/);
    assert.match(planner, /ws\.kg_unavailable \? "unavailable — signal skipped"/);
});

test("C5: the five-item block is 'Plan checks' and no view claims to be the seven-signal decomposition", () => {
    assert.match(planner, /Plan checks/);
    assert.doesNotMatch(planner, /Score Breakdown|Score Decomposition/);
    assert.match(planner, /They do not sum to the score/);
});

test("D2: items, meals and the day total show the backend's Atwater flag", () => {
    assert.match(planner, /<AtwaterFlag ok=\{score\.atwater_ok\}/);
    assert.match(planner, /<AtwaterFlag ok=\{meal\._atwaterOk\}/);
    assert.match(planner, /ns\.atwater_ok === false/);
});

test("E3: override payload carries the typed rationale, not a fixed string", () => {
    assert.doesNotMatch(planner, /"Doctor override" : undefined/);
    assert.match(planner, /overrideReasons\[`kg-\$\{idx\}`\]/);
    assert.match(planner, /disabled=\{!reviewed \|\| !consent \|\| missingRationale\}/);
});

test("E5: an 'Excluded by clinical constraints' panel renders food + reason when the API sends them", () => {
    assert.match(planner, /Excluded by clinical constraints/);
    assert.match(planner, /data\.excluded_foods/);
    assert.match(planner, /\{x\.food\}[\s\S]*\{x\.reason\}/);
});
