"use client";

import { Suspense, useEffect, useState } from "react";
import { useRouter, useSearchParams } from "next/navigation";
import { supabase } from "@/lib/supabase";
import { backendAuth, persistBackendToken } from "@/lib/api";
import { afterSignIn } from "@/lib/afterSignIn";

const ADMIN_EMAIL = process.env.NEXT_PUBLIC_ADMIN_EMAIL;

function AuthCallbackContent() {
    const router = useRouter();
    const searchParams = useSearchParams();
    const [status, setStatus] = useState<"loading" | "error">("loading");
    const [errorMsg, setErrorMsg] = useState("");

    useEffect(() => {
        // Get role from localStorage (set by signInWithGoogle in AuthContext)
        const storedRole = typeof window !== "undefined" ? window.localStorage.getItem("rcGoogleOAuthRole") : null;
        const role = (storedRole ?? searchParams.get("role") ?? "patient") as "doctor" | "patient";

        const finish = async () => {
            // Supabase writes the session into storage after the OAuth redirect.
            // getSession() picks it up reliably on the first call here.
            const { data, error: sessionError } = await supabase.auth.getSession();

            if (sessionError) {
                console.error("Session error:", sessionError);
                setErrorMsg(`Session error: ${sessionError.message}`);
                setStatus("error");
                return;
            }
            if (!data.session) {
                console.warn("No session found after OAuth redirect");
                setErrorMsg("Could not retrieve session after authentication. Please try again.");
                setStatus("error");
                return;
            }
            console.log("Session retrieved. User email:", data.session.user?.email, "Role from storage:", storedRole);

            const { session } = data;
            const userEmail = session.user?.email;

            // Check if user is admin
            if (userEmail === ADMIN_EMAIL) {
              // Admin user - set auth token and redirect to admin dashboard
              if (session.access_token) {
                // Store admin session in localStorage
                if (typeof window !== "undefined") {
                  window.localStorage.setItem("adminAuthToken", session.access_token);
                }
              }
              router.replace("/admin/dashboard");
              return;
            }

            // Regular user - only allow Google OAuth (must have role in localStorage)
            if (!storedRole) {
              // No role stored = not coming from proper Google OAuth flow
              await supabase.auth.signOut();
              setErrorMsg("Invalid authentication flow. Please use the login or register page.");
              setStatus("error");
              return;
            }

            // Proceed with normal flow
            // Exchange the Supabase access token for a RasaCare backend JWT.
            let next: string;
            try {
                const tokenResponse = await backendAuth.loginWithSupabase(
                    session.access_token,
                    role,
                );
                persistBackendToken(tokenResponse.access_token);
                if (tokenResponse.profile_needs_update) window.localStorage.setItem("rcDoctorProfileIncomplete", "1");
                else window.localStorage.removeItem("rcDoctorProfileIncomplete");
                next = afterSignIn(tokenResponse);
            } catch (err: any) {
                await supabase.auth.signOut();
                setErrorMsg(err.message || "Failed to complete authentication. Please try again.");
                setStatus("error");
                return;
            }

            // Full load, so the auth context starts from the new token.
            window.location.replace(next);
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
                <p className="text-sm font-medium text-gray-700">Completing authentication…</p>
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
                        <p className="text-sm font-medium text-gray-700">Completing authentication...</p>
                    </div>
                </div>
            }
        >
            <AuthCallbackContent />
        </Suspense>
    );
}
