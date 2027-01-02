"use client";

import { createContext, useContext, useEffect, useRef, useState } from "react";
import { User, Session, AuthChangeEvent } from "@supabase/supabase-js";
import { supabase } from "@/lib/supabase";
import { useRouter } from "next/navigation";
import { api, backendAuth, setApiAuthToken, hasStaticBackendToken } from "@/lib/api";

type AuthRole = "doctor" | "patient";

interface AuthContextType {
    user: User | null;
    session: Session | null;
    loading: boolean;
    hasBackendToken: boolean;
    logout: () => Promise<void>;
    login: (email: string, password: string, expectedRole?: AuthRole, captchaToken?: string) => Promise<{ error: any }>;
    signInWithGoogle: (role: AuthRole) => Promise<{ error: any }>;
    signInWithGitHub: (role: AuthRole) => Promise<{ error: any }>;
    register: (
        email: string,
        password: string,
        name: string,
        metadata?: Record<string, any>,
        captchaToken?: string
    ) => Promise<{ error: any; data: any }>;
    updateProfile: (data: { displayName?: string; email?: string }) => Promise<{ user: User | null; error: any }>;
    reauthenticateBackend: (password: string) => Promise<{ error: any }>;
    reauthenticateWithSupabase: () => Promise<{ error: any }>;
    role: AuthRole | null;
    patientCode: string | null;
}

const AuthContext = createContext<AuthContextType>({
    user: null,
    session: null,
    loading: true,
    hasBackendToken: false,
    logout: async () => { },
    login: async () => ({ error: null }),
    signInWithGoogle: async () => ({ error: null }),
    signInWithGitHub: async () => ({ error: null }),
    register: async () => ({ error: null, data: null }),
    updateProfile: async () => ({ user: null, error: null }),
    reauthenticateBackend: async () => ({ error: null }),
    reauthenticateWithSupabase: async () => ({ error: null }),
    role: null,
    patientCode: null,
});

export const useAuth = () => useContext(AuthContext);

const isAuthRole = (value: unknown): value is AuthRole => value === "doctor" || value === "patient";

const decodeJwtPayload = (token: string): Record<string, any> | null => {
    try {
        const [, payload] = token.split(".");
        if (!payload || typeof window === "undefined") {
            return null;
        }

        const base64 = payload.replace(/-/g, "+").replace(/_/g, "/");
        const padded = base64.padEnd(base64.length + ((4 - (base64.length % 4)) % 4), "=");
        return JSON.parse(window.atob(padded));
    } catch {
        return null;
    }
};

export const AuthProvider = ({ children }: { children: React.ReactNode }) => {
    const BACKEND_TOKEN_KEY = "rcBackendToken";
    const [user, setUser] = useState<User | null>(null);
    const [session, setSession] = useState<Session | null>(null);
    const [loading, setLoading] = useState(true);
    const [role, setRole] = useState<AuthRole | null>(null);
    const [patientCode, setPatientCode] = useState<string | null>(null);
    const [hasBackendToken, setHasBackendToken] = useState(hasStaticBackendToken);
    const [patientSyncSignature, setPatientSyncSignature] = useState<string | null>(null);
    const [showTimeoutWarning, setShowTimeoutWarning] = useState(false);
    const inactivityTimerRef = useRef<ReturnType<typeof setTimeout> | null>(null);
    const warningTimerRef = useRef<ReturnType<typeof setTimeout> | null>(null);
    const router = useRouter();

    const INACTIVITY_MS = 14 * 60 * 1000; // 14 min → show warning
    const WARNING_MS    =      60 * 1000; //  1 min → sign out

    const clearTimers = () => {
        if (inactivityTimerRef.current) clearTimeout(inactivityTimerRef.current);
        if (warningTimerRef.current)    clearTimeout(warningTimerRef.current);
    };

    const scheduleInactivity = () => {
        clearTimers();
        setShowTimeoutWarning(false);
        inactivityTimerRef.current = setTimeout(() => {
            setShowTimeoutWarning(true);
            warningTimerRef.current = setTimeout(async () => {
                setShowTimeoutWarning(false);
                await supabase.auth.signOut();
                setUser(null);
                setSession(null);
                setRole(null);
                setPatientCode(null);
                persistBackendToken(null);
                router.push("/login");
            }, WARNING_MS);
        }, INACTIVITY_MS);
    };

    const resetInactivityTimer = () => {
        if (showTimeoutWarning) setShowTimeoutWarning(false);
        scheduleInactivity();
    };

    const updateBackendTokenState = (tokenPresent: boolean) => {
        setHasBackendToken(hasStaticBackendToken || tokenPresent);
    };

    const disableDemoMode = () => {
        if (typeof window !== "undefined") {
            window.localStorage.removeItem("isDemo");
        }
    };

    const getStoredBackendRole = (): AuthRole | null => {
        if (typeof window === "undefined") {
            return null;
        }

        const storedToken = window.localStorage.getItem(BACKEND_TOKEN_KEY);
        if (!storedToken) {
            return null;
        }

        const tokenRole = String(decodeJwtPayload(storedToken)?.role ?? "").toLowerCase();
        return isAuthRole(tokenRole) ? tokenRole : null;
    };

    const getStoredPatientCode = (): string | null => {
        if (typeof window === "undefined") return null;
        const token = window.localStorage.getItem(BACKEND_TOKEN_KEY);
        return (token && decodeJwtPayload(token)?.patient_code) || null;
    };

    const persistBackendToken = (token: string | null) => {
        if (typeof window !== "undefined") {
            if (token) {
                window.localStorage.setItem(BACKEND_TOKEN_KEY, token);
            } else {
                window.localStorage.removeItem(BACKEND_TOKEN_KEY);
            }
        }
        setApiAuthToken(token);
        updateBackendTokenState(!!token);
    };

    const persistSupabaseRole = async (nextRole: AuthRole) => {
        const { data } = await supabase.auth.getUser();
        const currentUser = data.user;
        if (!currentUser || currentUser.user_metadata?.role === nextRole) {
            return;
        }

        await supabase.auth.updateUser({
            data: {
                ...currentUser.user_metadata,
                role: nextRole,
            },
        });
    };

    const applyUserContext = (nextUser: User | null) => {
        setUser(nextUser);
        if (!nextUser) {
            setRole(null);
            setPatientCode(null);
            setPatientSyncSignature(null);
            return;
        }

        disableDemoMode();

        const metadataRole = nextUser.user_metadata?.role;
        const backendRole = getStoredBackendRole();
        // The API's token wins. Account metadata is editable by the user and can be stale.
        if (backendRole) {
            setRole(backendRole);
        } else if (isAuthRole(metadataRole)) {
            setRole(metadataRole);
        } else if (nextUser.email?.includes("doc")) {
            setRole("doctor");
        } else {
            setRole(null);
        }

        setPatientCode(getStoredPatientCode() ?? nextUser.user_metadata?.patient_code ?? null);
    };

    useEffect(() => {
        const getSession = async () => {
            const { data: { session } } = await supabase.auth.getSession();
            setSession(session);
            applyUserContext(session?.user ?? null);
            setLoading(false);
        };

        // Restore backend token if present in storage (so API calls keep working after refresh).
        if (typeof window !== "undefined") {
            const storedToken = window.localStorage.getItem(BACKEND_TOKEN_KEY);
            if (storedToken) {
                setApiAuthToken(storedToken);
                updateBackendTokenState(true);
            } else {
                updateBackendTokenState(false);
            }
        }

        getSession();

        const onBackendTokenInvalid = async () => {
            persistBackendToken(null);
            await supabase.auth.signOut();
            setSession(null);
            applyUserContext(null);
            router.push("/login");
        };

        const onBackendTokenUpdated = async (event: Event) => {
            const token = (event as CustomEvent<{ token?: string | null }>).detail?.token ?? null;
            setApiAuthToken(token);
            updateBackendTokenState(!!token);

            const { data } = await supabase.auth.getUser();
            applyUserContext(data.user ?? null);
        };

        if (typeof window !== "undefined") {
            window.addEventListener("rc-backend-token-invalid", onBackendTokenInvalid);
            window.addEventListener("rc-backend-token-updated", onBackendTokenUpdated);
        }

        const { data: { subscription } } = supabase.auth.onAuthStateChange((_event: AuthChangeEvent, session: Session | null) => {
            setSession(session);
            applyUserContext(session?.user ?? null);
            setLoading(false);
        });

        return () => {
            if (typeof window !== "undefined") {
                window.removeEventListener("rc-backend-token-invalid", onBackendTokenInvalid);
                window.removeEventListener("rc-backend-token-updated", onBackendTokenUpdated);
            }
            subscription.unsubscribe();
        };
    }, []);

    const login = async (email: string, password: string, expectedRole?: AuthRole, captchaToken?: string) => {
        const { data: signInData, error } = await supabase.auth.signInWithPassword({
            email,
            password,
            ...(captchaToken ? { options: { captchaToken } } : {}),
        });

        if (error) {
            // A Google-registered account has no password, so Supabase just says "invalid credentials".
            if (/invalid login credentials/i.test(error.message)) {
                const providers = await backendAuth.checkProvider(email);
                if (providers.includes("google") && !providers.includes("email")) {
                    return {
                        error: new Error(
                            "This email is registered with Google. Please use “Sign in with Google” to log in."
                        ),
                    };
                }
            }
            return { error };
        }

        if (expectedRole) {
            const { data: userData } = await supabase.auth.getUser();
            const userRole = userData.user?.user_metadata?.role;
            if (userRole && userRole !== expectedRole) {
                await supabase.auth.signOut();
                applyUserContext(null);
                return {
                    error: new Error("This account is not authorized for the selected portal."),
                };
            }
        }

        if (signInData.session?.access_token) {
            try {
                const tokenResponse = await backendAuth.loginWithSupabase(
                    signInData.session.access_token,
                    expectedRole,
                );
                persistBackendToken(tokenResponse.access_token);
                if (typeof window !== "undefined") {
                    if (tokenResponse.profile_needs_update) {
                        window.localStorage.setItem("rcDoctorProfileIncomplete", "1");
                    } else {
                        window.localStorage.removeItem("rcDoctorProfileIncomplete");
                    }
                }
                const activeRole = tokenResponse.role?.toLowerCase();
                if (isAuthRole(activeRole)) {
                    setRole(activeRole);
                    setPatientCode(tokenResponse.patient_code ?? null);
                    persistSupabaseRole(activeRole).catch((metadataError) => {
                        console.warn("Unable to persist Supabase role metadata", metadataError);
                    });
                }
            } catch (backendError: any) {
                await supabase.auth.signOut();
                applyUserContext(null);
                return { error: backendError };
            }
        }

        return { error: null };
    };

    const signInWithGoogle = async (role: AuthRole) => {
        const siteUrl =
            process.env.NEXT_PUBLIC_SITE_URL ||
            (typeof window !== "undefined" ? window.location.origin : "http://localhost:3000");

        // Store role in localStorage before OAuth (query params may be lost)
        if (typeof window !== "undefined") {
            window.localStorage.setItem("rcGoogleOAuthRole", role);
        }

        const { error } = await supabase.auth.signInWithOAuth({
            provider: "google",
            options: {
                redirectTo: `${siteUrl}/auth/callback`,
                queryParams: {
                    // Ask Google to always show the account picker
                    prompt: "select_account",
                },
            },
        });
        return { error };
    };

    const signInWithGitHub = async (role: AuthRole) => {
        const siteUrl =
            process.env.NEXT_PUBLIC_SITE_URL ||
            (typeof window !== "undefined" ? window.location.origin : "http://localhost:3000");

        // Store role in localStorage before OAuth
        if (typeof window !== "undefined") {
            window.localStorage.setItem("rcGoogleOAuthRole", role);
        }

        const { error } = await supabase.auth.signInWithOAuth({
            provider: "github",
            options: {
                redirectTo: `${siteUrl}/auth/callback`,
            },
        });
        return { error };
    };

    const register = async (
        email: string,
        password: string,
        name: string,
        metadata?: Record<string, any>,
        captchaToken?: string
    ) => {
        const { data, error } = await supabase.auth.signUp({
            email,
            password,
            options: {
                ...(captchaToken ? { captcha_token: captchaToken } : {}),
                data: {
                    full_name: name,
                    role: metadata?.role ?? "patient",
                    ...metadata,
                },
            },
        });

        // Supabase hides duplicate emails: an existing account comes back as a user with no identities.
        // (With email confirmation off, Supabase returns an explicit "User already registered" error instead.)
        const isDuplicate = error
            ? /already registered/i.test(error.message)
            : Boolean(data.user) && (data.user?.identities?.length ?? 1) === 0;
        if (isDuplicate) {
            const providers = await backendAuth.checkProvider(email);
            return {
                data,
                error: new Error(
                    providers.includes("google") && !providers.includes("email")
                        ? "This email is already registered with Google. Please use “Sign in with Google” instead."
                        : "An account with this email already exists. Please sign in."
                ),
            };
        }

        // Only attempt backend sync if Supabase returned a session (i.e. email confirmation is disabled).
        // If email confirmation is required, data.session is null — user gets a backend token on first login.
        if (!error && data.session?.access_token) {
            try {
                const targetRole = (metadata?.role ?? "patient") as AuthRole | "admin";

                // Exchange Supabase token for a backend JWT.
                // /login/supabase upserts the user row, so this is safe even if the webhook hasn't fired yet.
                const backendToken = await backendAuth.loginWithSupabase(data.session.access_token, targetRole);
                persistBackendToken(backendToken.access_token);

                const phoneMeta = metadata?.phone;
                const patientCodeMeta = metadata?.patient_code;
                const dobMeta = metadata?.dob;
                const genderMeta = metadata?.gender;
                if (targetRole === "patient" && phoneMeta && patientCodeMeta) {
                    await api.syncPatientProfile({
                        name,
                        phone: phoneMeta,
                        patient_code: patientCodeMeta,
                        dob: dobMeta,
                        gender: genderMeta,
                    });
                }
            } catch (backendError) {
                return { data, error: backendError };
            }
        }

        return { data, error };
    };

    const updateProfile = async (data: { displayName?: string; email?: string }) => {
        const updates: any = {};
        if (data.email) updates.email = data.email;
        if (data.displayName) updates.data = { ...user?.user_metadata, full_name: data.displayName };

        const { data: userData, error } = await supabase.auth.updateUser(updates);

        if (userData.user) {
            setUser(userData.user);
        }

        return { user: userData.user, error };
    };

    const logout = async () => {
        await supabase.auth.signOut();
        setUser(null);
        setSession(null);
        setRole(null);
        setPatientCode(null);
        persistBackendToken(null);
        if (typeof window !== "undefined") {
            window.localStorage.removeItem("rcDoctorProfileIncomplete");
        }
        router.push("/");
    };

    const reauthenticateBackend = async (password: string) => {
        if (!user?.email) {
            return { error: new Error("No active user session. Please sign in again.") };
        }

        try {
            const tokenResponse = await backendAuth.login(user.email, password, role ?? undefined);
            persistBackendToken(tokenResponse.access_token);
            return { error: null };
        } catch (backendError: any) {
            return { error: backendError };
        }
    };

    const reauthenticateWithSupabase = async () => {
        try {
            const { data } = await supabase.auth.getSession();
            const accessToken = data.session?.access_token;
            if (!accessToken) {
                return { error: new Error("No active Supabase session. Please sign in again.") };
            }
            const tokenResponse = await backendAuth.loginWithSupabase(accessToken, role ?? undefined);
            persistBackendToken(tokenResponse.access_token);
            return { error: null };
        } catch (backendError: any) {
            return { error: backendError };
        }
    };

    // ── Session inactivity timeout ────────────────────────────────────────────
    useEffect(() => {
        if (!user) {
            clearTimers();
            setShowTimeoutWarning(false);
            return;
        }

        const ACTIVITY_EVENTS = ["mousemove", "mousedown", "keypress", "touchstart", "scroll"] as const;
        const handleActivity = () => resetInactivityTimer();

        scheduleInactivity();
        ACTIVITY_EVENTS.forEach((e) => window.addEventListener(e, handleActivity, { passive: true }));

        return () => {
            clearTimers();
            ACTIVITY_EVENTS.forEach((e) => window.removeEventListener(e, handleActivity));
        };
    }, [user]);

    useEffect(() => {
        if (!user || role !== "patient" || !hasBackendToken) {
            return;
        }

        const metadata = user.user_metadata ?? {};
        const phone = metadata.phone;
        const code = metadata.patient_code;
        // A token with a patient code means the record exists. Never write metadata over it.
        if (!phone || !code || getStoredPatientCode()) {
            return;
        }

        const fullName = metadata.full_name || metadata.name || user.email || "Patient";
        const signature = `${user.id}:${code}:${phone}:${fullName}`;
        if (patientSyncSignature === signature) {
            return;
        }

        const syncProfile = async () => {
            try {
                await api.syncPatientProfile({
                    name: fullName,
                    phone,
                    patient_code: code,
                    dob: metadata.dob,
                    gender: metadata.gender,
                });
                setPatientSyncSignature(signature);
            } catch (syncError) {
                console.error("Failed to sync patient profile", syncError);
            }
        };

        syncProfile();
    }, [user, role, hasBackendToken, patientSyncSignature]);

    return (
        <AuthContext.Provider
            value={{
                user,
                session,
                loading,
                hasBackendToken,
                logout,
                login,
                signInWithGoogle,
                signInWithGitHub,
                register,
                updateProfile,
                reauthenticateBackend,
                reauthenticateWithSupabase,
                role,
                patientCode,
            }}
        >
            {children}
            {showTimeoutWarning && (
                <div
                    style={{
                        position: "fixed",
                        bottom: "1.5rem",
                        left: "50%",
                        transform: "translateX(-50%)",
                        zIndex: 9999,
                        background: "#1e293b",
                        color: "#f8fafc",
                        borderRadius: "0.75rem",
                        padding: "1rem 1.5rem",
                        display: "flex",
                        alignItems: "center",
                        gap: "1rem",
                        boxShadow: "0 4px 24px rgba(0,0,0,0.4)",
                        fontSize: "0.9rem",
                        maxWidth: "90vw",
                    }}
                >
                    <span>You&apos;ll be signed out in 60 seconds due to inactivity.</span>
                    <button
                        onClick={resetInactivityTimer}
                        style={{
                            background: "#3b82f6",
                            color: "#fff",
                            border: "none",
                            borderRadius: "0.5rem",
                            padding: "0.4rem 1rem",
                            cursor: "pointer",
                            fontWeight: 600,
                            whiteSpace: "nowrap",
                        }}
                    >
                        Stay signed in
                    </button>
                </div>
            )}
        </AuthContext.Provider>
    );
};
