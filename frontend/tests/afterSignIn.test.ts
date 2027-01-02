import { test } from "node:test";
import assert from "node:assert/strict";
import { afterSignIn } from "../lib/afterSignIn.ts";

test("an existing account goes to its portal, never to profile setup", () => {
    assert.equal(afterSignIn({ role: "DOCTOR" }), "/doctor/dashboard");
    assert.equal(afterSignIn({ role: "PATIENT", patient_code: "RC-123456" }), "/patient/dashboard");
    assert.equal(afterSignIn({ role: "PATIENT", patient_code: null }), "/auth/complete-profile");
});
