// Run: node --experimental-strip-types --test tests/
import { test } from "node:test";
import assert from "node:assert/strict";
import { readdirSync, readFileSync, statSync } from "node:fs";
import { join, dirname } from "node:path";
import { fileURLToPath } from "node:url";
import { PAPER_FACTS, PAPER_LABELS } from "../lib/paperFacts.ts";

const ROOT = join(dirname(fileURLToPath(import.meta.url)), "..");

test("paper facts are pinned", () => {
    assert.equal(PAPER_FACTS.dietPlanAgreementPct, 87.88);
    assert.equal(PAPER_FACTS.prakritiHoldoutPct, 85.6);
    assert.equal(PAPER_FACTS.prakritiCvPct, 86.74);
    assert.equal(PAPER_FACTS.herbCount, 12543);
    assert.deepEqual(PAPER_FACTS.constraintHandlers, { medical: 22, surgical: 6 });
    assert.deepEqual(PAPER_FACTS.constraintCoverage, { medicalCodes: 33, surgicalStates: 8 });
    assert.equal(PAPER_FACTS.kgRelationships, 4882);
    assert.equal(PAPER_FACTS.kgRelationTypes.length, 6);
    const w = Object.values(PAPER_FACTS.signalWeights).reduce((a, b) => a + b, 0);
    assert.ok(Math.abs(w - 1) < 1e-9, `signal weights sum to ${w}`);
});

test("agreement label never says clinical accuracy", () => {
    assert.match(PAPER_LABELS.dietPlanAgreementLong, /internal evaluation/);
    for (const v of Object.values(PAPER_LABELS)) assert.doesNotMatch(v, /accuracy/i);
});

// Stale landing-page statistics that must not reappear outside paperFacts.ts.
// "20 MCQs"/"20 questions" are intentionally not banned: the code has 20 questions (see AUDIT.md, Issue 2).
const BANNED = [/89\.1/, /clinical accuracy/i, /\b25k\b/i, /25,000/, /\b10 (clinical )?conditions\b/i, /\b700[- ]herb/i, /"700"/, /\b741\b/];

function* sourceFiles(dir: string): Generator<string> {
    for (const name of readdirSync(dir)) {
        const p = join(dir, name);
        if (statSync(p).isDirectory()) yield* sourceFiles(p);
        else if (/\.(tsx?|jsx?)$/.test(name) && !p.endsWith("paperFacts.ts")) yield p;
    }
}

test("no hardcoded stale statistics in app/components/lib", () => {
    const hits: string[] = [];
    for (const d of ["app", "components", "lib"]) {
        for (const f of sourceFiles(join(ROOT, d))) {
            readFileSync(f, "utf8").split("\n").forEach((line, i) => {
                for (const re of BANNED) if (re.test(line)) hits.push(`${f}:${i + 1}: ${line.trim()}`);
            });
        }
    }
    assert.deepEqual(hits, []);
});
