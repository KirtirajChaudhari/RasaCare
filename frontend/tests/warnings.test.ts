import { test } from "node:test";
import assert from "node:assert/strict";
import { severitySummary, VIRUDDHA_WARNING_TYPES } from "../lib/warnings.ts";

test("severity summary shows counts per severity instead of a flat 0", () => {
    assert.equal(severitySummary(undefined), "0");
    assert.equal(severitySummary({}), "0");
    assert.equal(severitySummary({ medium: 1 }), "1 medium");
    assert.equal(severitySummary({ medium: 1, high: 2 }), "2 high · 1 medium");
});

test("virya conflicts count as viruddha warnings", () => {
    assert.ok(VIRUDDHA_WARNING_TYPES.includes("virya_conflict"));
});

import { otherObservations, routeKgWarnings, splitKgSource } from "../lib/warnings.ts";

test("C2: KG info items are not warnings and keep their override index", () => {
    const items = [
        { type: "kg_info", severity: "low", message: "'Jeera Rice' pacifies Kapha (source: dosha_food_rules_v2)", food: "Jeera Rice" },
        { type: "kg_conflict", severity: "high", message: "Avoid 'Curd' because it aggravates Kapha (source: KG)", food: "Curd" },
    ];
    const r = routeKgWarnings(items);
    assert.deepEqual(r.conflicts.map((w) => w.idx), [1]);
    assert.deepEqual(r.info.map((w) => w.food), ["Jeera Rice"]);
    assert.equal(r.unavailable, false);
    assert.equal(routeKgWarnings([{ type: "kg_unavailable", severity: "low", message: "KG unavailable" }]).unavailable, true);
});

test("C2: no rendered KG body is empty; provenance is split out", () => {
    assert.deepEqual(splitKgSource("'Jeera Rice' pacifies Kapha (source: dosha_food_rules_v2)"), {
        body: "'Jeera Rice' pacifies Kapha", source: "dosha_food_rules_v2",
    });
    assert.deepEqual(splitKgSource("no provenance"), { body: "no provenance", source: null });
});

test("C2: clinical observations do not repeat viruddha or KG items", () => {
    const obs = otherObservations([
        { type: "virya_conflict", severity: "medium", message: "x" },
        { type: "kg_info", severity: "low", message: "y" },
        { type: "apathya_food", severity: "medium", message: "z" },
    ]);
    assert.deepEqual(obs.map((w) => w.type), ["apathya_food"]);
});

import { missingOverrideRationale } from "../lib/warnings.ts";

test("E3: a ticked override without a rationale blocks saving", () => {
    assert.equal(missingOverrideRationale({}, {}, {}), false);
    assert.equal(missingOverrideRationale({ 0: true }, {}, {}), true);
    assert.equal(missingOverrideRationale({ 0: true }, {}, { "kg-0": "   " }), true);
    assert.equal(missingOverrideRationale({ 0: true }, { 2: true }, { "kg-0": "tolerated", "viruddha-2": "" }), true);
    assert.equal(missingOverrideRationale({ 0: true }, { 2: true }, { "kg-0": "tolerated", "viruddha-2": "cooked separately" }), false);
    assert.equal(missingOverrideRationale({ 0: false }, {}, {}), false);
});
