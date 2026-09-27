// Run: node --experimental-strip-types --test tests/
import { test } from "node:test";
import assert from "node:assert/strict";
import { readdirSync, readFileSync, statSync } from "node:fs";
import { join, dirname } from "node:path";
import { fileURLToPath } from "node:url";
import { PAPER_FACTS, PAPER_LABELS, liveCount } from "../lib/paperFacts.ts";

const ROOT = join(dirname(fileURLToPath(import.meta.url)), "..");

test("paper facts are pinned", () => {
    assert.equal(PAPER_FACTS.dietPlanAccuracyPct, 87.88);
    assert.equal(PAPER_FACTS.dietEvalProfiles, 16);
    assert.equal(PAPER_FACTS.prakritiHoldoutPct, 85.6);
    assert.equal(PAPER_FACTS.prakritiCvPct, 86.74);
    assert.equal(PAPER_FACTS.kgHerbNodes, 12543);
    assert.equal(PAPER_FACTS.kgNodes, 23756);
    assert.deepEqual(PAPER_FACTS.constraintHandlers, { medical: 22, surgical: 6 });
    assert.deepEqual(PAPER_FACTS.constraintCoverage, { medicalCodes: 33, surgicalStates: 8 });
    assert.equal(PAPER_FACTS.kgRelationships, 4882);
    assert.equal(PAPER_FACTS.kgRelationTypes.length, 6);
    const w = Object.values(PAPER_FACTS.signalWeights).reduce((a, b) => a + b, 0);
    assert.ok(Math.abs(w - 1) < 1e-9, `signal weights sum to ${w}`);
});

test("the two accuracy figures are labelled as what they measure", () => {
    assert.equal(PAPER_LABELS.dietPlanAccuracyLong, "87.88% diet-plan accuracy (internal 16-profile evaluation)");
    assert.equal(PAPER_LABELS.prakritiAccuracyLong, "85.6% Prakriti classifier accuracy (holdout)");
    for (const v of Object.values(PAPER_LABELS)) assert.doesNotMatch(v, /clinical accuracy/i);
});

test("live counts show a dash, never a fallback number, until loaded", () => {
    assert.equal(liveCount(null), "—");
    assert.equal(liveCount(undefined), "—");
    assert.equal(liveCount(699), "699");
    assert.equal(liveCount(0), "0");
});

test("landing stat values come from paperFacts or live counts only", () => {
    const page = readFileSync(join(ROOT, "app", "page.tsx"), "utf8");
    const literalVals = page.match(/val:\s*["'`][^"'`]*\d/g) ?? [];
    assert.deepEqual(literalVals, []);
});

// Stale landing-page statistics that must not reappear outside paperFacts.ts.
// "20 MCQs"/"20 questions" are intentionally not banned: the code has 20 questions (AUDIT.md B1).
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
