// A2/A3: auth-screen claims must match what the code does (AUDIT.md A2, A3).
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { join, dirname } from "node:path";
import { fileURLToPath } from "node:url";

const ROOT = join(dirname(fileURLToPath(import.meta.url)), "..");
const PAGES = ["app/(auth)/login/page.tsx", "app/(auth)/register/page.tsx"].map((p) => [p, readFileSync(join(ROOT, p), "utf8")] as const);

test("transport claim is TLS, not end-to-end encryption", () => {
    for (const [p, src] of PAGES) {
        assert.doesNotMatch(src, /end-to-end encrypt/i, p);
        assert.match(src, /Encrypted in transit \(TLS\)/, p);
        assert.match(src, /HIPAA-aligned/, p);
    }
});

test("doctor copy describes self-registration with no approval step", () => {
    // The backend has no approval state: /auth/login/supabase upserts the user with the requested role.
    const stale = [/onboarded by the clinic admin/i, /Admin onboards/i, /may review new doctor accounts/i, /issued credentials/i];
    for (const [p, src] of PAGES) {
        for (const re of stale) assert.doesNotMatch(src, re, `${p}: ${re}`);
        assert.match(src, /no admin approval step/, p);
    }
});
