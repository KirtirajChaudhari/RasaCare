"use client";

import { Suspense, useEffect, useState } from "react";
import { useRouter, useSearchParams } from "next/navigation";
import { supabase } from "@/lib/supabase";
import { backendAuth, persistBackendToken } from "@/lib/api";

function AuthCallbackContent() {
    const router = useRouter();
    const searchParams = useSearchParams();
    const [status, setStatus] = useState<"loading" | "error">("loading");
    const [errorMsg, setErrorMsg] = useState("");

    useEffect(() => {
        console.log("useEffect fired");  // ADD THIS LINE HERE

        // Read role from localStorage (primary, set before OAuth redirect)
        // Fall back to query param for backwards compatibility
        const storedRole = typeof window !== "undefined"
            ? window.localStorage.getItem("rcGoogleOAuthRole")
            : null;
        const queryRole = searchParams.get("role");

        let role: "doctor" | "patient" = "patient";
        if (storedRole === "doctor" || storedRole === "patient") {
            role = storedRole;
        } else if (queryRole === "doctor" || queryRole === "patient") {
            role = queryRole;
        }

        const finish = async () => {
            // Retry session retrieval (Supabase needs time to process OAuth callback)
            let sessionError, session;
            for (let i = 0; i < 10; i++) {
                const { data, error } = await supabase.auth.getSession();
                if (data.session) {
                    session = data.session;
                    break;
                }
                sessionError = error;
                if (i < 9) await new Promise(r => setTimeout(r, 100));
            }

            if (sessionError || !session) {
                setErrorMsg("Could not retrieve session after Google sign-in. Please try again.");
                setStatus("error");
                // Clean up stored role on error
                if (typeof window !== "undefined") {
                    window.localStorage.removeItem("rcGoogleOAuthRole");
                }
                return;
            }

            // Exchange the Supabase access token for a RasaCare backend JWT.
            try {
                const tokenResponse = await backendAuth.loginWithSupabase(
                    session.access_token,
                    role,
                );
                persistBackendToken(tokenResponse.access_token);
                // Clean up stored role after successful login
                if (typeof window !== "undefined") {
                    window.localStorage.removeItem("rcGoogleOAuthRole");
                }
            } catch (err: any) {
                await supabase.auth.signOut();
                setErrorMsg(err.message || "Failed to connect Google account to RasaCare backend.");
                setStatus("error");
                // Clean up stored role on error
                if (typeof window !== "undefined") {
                    window.localStorage.removeItem("rcGoogleOAuthRole");
                }
                return;
            }

            router.replace(role === "doctor" ? "/doctor/dashboard" : "/patient/dashboard");
        };

        finish();
    }, []);

    if (status === "error") {
        return (
            <div className="flex min-h-screen items-center justify-center bg-[#0c3c2e]">
                <div className="rounded-3xl bg-white p-10 text-center shadow-2xl max-w-md">
                    <p className="text-lg font-semibold text-red-700">Sign-in failed</p>
                    <p className="mt-2 text-sm text-gray-600">{errorMsg}</p>
                    <a
                        href="/login"
                        className="mt-6 inline-block rounded-2xl bg-[#224d39] px-6 py-3 text-sm font-semibold text-white hover:bg-[#1b3c2c]"
                    >
                        Back to login
                    </a>
                </div>
            </div>
        );
    }

    return (
        <div className="flex min-h-screen items-center justify-center bg-[#0c3c2e]">
            <div className="rounded-3xl bg-white p-10 text-center shadow-2xl">
                <div className="mx-auto mb-4 h-10 w-10 animate-spin rounded-full border-4 border-green-200 border-t-green-700" />
                <p className="text-sm font-medium text-gray-700">Completing Google sign-in…</p>
            </div>
        </div>
    );
}

export default function AuthCallbackPage() {
    return (
        <Suspense
            fallback={
                <div className="flex min-h-screen items-center justify-center bg-[#0c3c2e]">
                    <div className="rounded-3xl bg-white p-10 text-center shadow-2xl">
                        <div className="mx-auto mb-4 h-10 w-10 animate-spin rounded-full border-4 border-green-200 border-t-green-700" />
                        <p className="text-sm font-medium text-gray-700">Completing Google sign-in...</p>
                    </div>
                </div>
            }
        >
            <AuthCallbackContent />
        </Suspense>
    );
}
