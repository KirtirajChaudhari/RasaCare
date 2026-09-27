// F3: one formatter, India Standard Time, zone-less backend timestamps read as UTC.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readdirSync, readFileSync, statSync } from "node:fs";
import { join, dirname } from "node:path";
import { fileURLToPath } from "node:url";
import { formatDate, formatDateTime } from "../lib/formatDate.ts";

const ROOT = join(dirname(fileURLToPath(import.meta.url)), "..");

test("naive backend timestamps are UTC and shown in IST", () => {
    // 16:55 UTC on 27 May = 22:25 IST, same calendar day
    assert.equal(formatDate("2026-05-27T16:55:39.843729"), "27 May 2026");
    assert.match(formatDateTime("2026-05-27T16:55:39.843729"), /27 May 2026.*10:25\s*pm/i);
    // 20:00 UTC is already the next day in IST
    assert.equal(formatDate("2026-06-20T20:00:00"), "21 Jun 2026");
    assert.equal(formatDate("2026-06-20T20:00:00Z"), "21 Jun 2026");
});

test("date-only strings are calendar dates, empties get the placeholder", () => {
    assert.equal(formatDate("1978-03-05"), "5 Mar 1978");
    assert.equal(formatDate(null), "—");
    assert.equal(formatDateTime(undefined, "Never"), "Never");
    assert.equal(formatDate("not a date"), "—");
});

function* tsx(dir: string): Generator<string> {
    for (const name of readdirSync(dir)) {
        const p = join(dir, name);
        if (statSync(p).isDirectory()) yield* tsx(p);
        else if (p.endsWith(".tsx")) yield p;
    }
}

test("no component formats dates on its own", () => {
    const hits: string[] = [];
    for (const d of ["app", "components"]) {
        for (const f of tsx(join(ROOT, d))) {
            readFileSync(f, "utf8").split("\n").forEach((line, i) => {
                if (/new Date\([^)]*\)\.toLocale(Date)?String\(\)/.test(line) || /\{patient\.last_visit \|\|/.test(line)) {
                    hits.push(`${f}:${i + 1}`);
                }
            });
        }
    }
    assert.deepEqual(hits, []);
});
