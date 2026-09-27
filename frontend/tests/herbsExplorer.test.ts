// A6: the herbs tab mixes single herbs, formulations and bhasmas; the herbs table has no category column.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { join, dirname } from "node:path";
import { fileURLToPath } from "node:url";

const ROOT = join(dirname(fileURLToPath(import.meta.url)), "..");
const explorer = readFileSync(join(ROOT, "components/features/HerbsExplorer.tsx"), "utf8");

test("A6: herbs tab is not labelled as a pure herb library", () => {
    assert.doesNotMatch(explorer, /Herbs Library/);
    assert.match(explorer, /Herbs &amp; Formulations/);
    assert.match(explorer, /no category field/);
});
