"use client";

import { createContext, useContext, useEffect, useState } from "react";
import { User, Session, AuthChangeEvent } from "@supabase/supabase-js";
import { supabase } from "@/lib/supabase";
import { useRouter } from "next/navigation";
import { api, backendAuth, setApiAuthToken, hasStaticBackendToken } from "@/lib/api";

interface AuthContextType {
    user: User | null;
    session: Session | null;
    loading: boolean;
    hasBackendToken: boolean;
    logout: () => Promise<void>;
    login: (email: string, password: string, expectedRole?: "doctor" | "patient") => Promise<{ error: any }>;
    signInWithGoogle: (role: "doctor" | "patient") => Promise<{ error: any }>;
    register: (
        email: string,
        password: string,
        name: string,
        metadata?: Record<string, any>
    ) => Promise<{ error: any; data: any }>;
    updateProfile: (data: { displayName?: string; email?: string }) => Promise<{ user: User | null; error: any }>;
    reauthenticateBackend: (password: string) => Promise<{ error: any }>;
    role: "doctor" | "patient" | null;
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
    register: async () => ({ error: null, data: null }),
    updateProfile: async () => ({ user: null, error: null }),
    reauthenticateBackend: async () => ({ error: null }),
    role: null,
    patientCode: null,
});

export const useAuth = () => useContext(AuthContext);

export const AuthProvider = ({ children }: { children: React.ReactNode }) => {
    const BACKEND_TOKEN_KEY = "rcBackendToken";
    const [user, setUser] = useState<User | null>(null);
    const [session, setSession] = useState<Session | null>(null);
    const [loading, setLoading] = useState(true);
    const [role, setRole] = useState<"doctor" | "patient" | null>(null);
    const [patientCode, setPatientCode] = useState<string | null>(null);
    const [hasBackendToken, setHasBackendToken] = useState(hasStaticBackendToken);
    const [patientSyncSignature, setPatientSyncSignature] = useState<string | null>(null);
    const router = useRouter();

    const updateBackendTokenState = (tokenPresent: boolean) => {
        setHasBackendToken(hasStaticBackendToken || tokenPresent);
    };

    const disableDemoMode = () => {
        if (typeof window !== "undefined") {
            window.localStorage.removeItem("isDemo");
        }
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
        if (metadataRole === "doctor" || metadataRole === "patient") {
            setRole(metadataRole);
        } else if (nextUser.email?.includes("doc")) {
            setRole("doctor");
        } else {
            setRole(null);
        }

        const code = nextUser.user_metadata?.patient_code;
        setPatientCode(code ?? null);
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

        if (typeof window !== "undefined") {
            window.addEventListener("rc-backend-token-invalid", onBackendTokenInvalid);
        }

        const { data: { subscription } } = supabase.auth.onAuthStateChange((_event: AuthChangeEvent, session: Session | null) => {
            setSession(session);
            applyUserContext(session?.user ?? null);
            setLoading(false);
        });

        return () => {
            if (typeof window !== "undefined") {
                window.removeEventListener("rc-backend-token-invalid", onBackendTokenInvalid);
            }
            subscription.unsubscribe();
        };
    }, []);

    const login = async (email: string, password: string, expectedRole?: "doctor" | "patient") => {
        const { error } = await supabase.auth.signInWithPassword({
            email,
            password,
        });

        if (!error && expectedRole) {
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

        if (!error) {
            try {
                const tokenResponse = await backendAuth.login(email, password, expectedRole);
                persistBackendToken(tokenResponse.access_token);
            } catch (backendError: any) {
                await supabase.auth.signOut();
                applyUserContext(null);
                return { error: backendError };
            }
        }

        return { error };
    };

    const signInWithGoogle = async (role: "doctor" | "patient") => {
        const siteUrl =
            process.env.NEXT_PUBLIC_SITE_URL ||
            (typeof window !== "undefined" ? window.location.origin : "http://localhost:3000");

        const { error } = await supabase.auth.signInWithOAuth({
            provider: "google",
            options: {
                redirectTo: `${siteUrl}/auth/callback?role=${role}`,
                queryParams: {
                    // Ask Google to always show the account picker
                    prompt: "select_account",
                },
            },
        });
        return { error };
    };

    const register = async (
        email: string,
        password: string,
        name: string,
        metadata?: Record<string, any>
    ) => {
        const { data, error } = await supabase.auth.signUp({
            email,
            password,
            options: {
                data: {
                    full_name: name,
                    role: metadata?.role ?? "patient",
                    ...metadata,
                },
            },
        });

        if (!error) {
            try {
                const targetRole = (metadata?.role ?? "patient") as "doctor" | "patient" | "admin";
                await backendAuth.ensureUser({
                    email,
                    password,
                    role: targetRole,
                });

                const backendToken = await backendAuth.login(email, password, targetRole);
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

    useEffect(() => {
        if (!user || role !== "patient" || !hasBackendToken) {
            return;
        }

        const metadata = user.user_metadata ?? {};
        const phone = metadata.phone;
        const code = metadata.patient_code;
        if (!phone || !code) {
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
                register,
                updateProfile,
                reauthenticateBackend,
                role,
                patientCode,
            }}
        >
            {children}
        </AuthContext.Provider>
    );
};
