// E4: the planner and the patient Diet Chart render the backend's disclaimer text.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { join, dirname } from "node:path";
import { fileURLToPath } from "node:url";

const ROOT = join(dirname(fileURLToPath(import.meta.url)), "..");
const read = (p: string) => readFileSync(join(ROOT, p), "utf8");

test("E4: disclaimer comes from the API response and is rendered", () => {
    const planner = read("components/features/DietGenerator.tsx");
    assert.match(planner, /disclaimer: data\.disclaimer/);
    assert.match(planner, /\{generatedDiet\.disclaimer\}/);
    const chart = read("components/patient/DietChartPage.tsx");
    assert.match(chart, /activePrescription\?\.disclaimer/);
    assert.equal((chart.match(/<strong>Disclaimer:<\/strong> \{disclaimer\}/g) ?? []).length, 2, "screen + print layout");
});

test("F2: Diet Chart names the prescribing doctor, never 'Your practitioner'", () => {
    const chart = read("components/patient/DietChartPage.tsx");
    assert.doesNotMatch(chart, /Your practitioner/);
    assert.match(chart, /activePrescription\?\.doctor_name/);
});
