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
