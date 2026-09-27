"use client";

import { useEffect, useState } from "react";
import { useAuth } from "@/contexts/AuthContext";
import { ShieldAlert, Loader2, LogOut, RefreshCw } from "lucide-react";

interface BackendReconnectCardProps {
    role?: "doctor" | "patient";
    className?: string;
}

export function BackendReconnectCard({ role: overrideRole, className = "" }: BackendReconnectCardProps) {
    const { reauthenticateWithSupabase, logout, user, role } = useAuth();
    const activeRole = overrideRole ?? role ?? "doctor";
    const [status, setStatus] = useState<"reconnecting" | "idle" | "error">("reconnecting");
    const [errorMessage, setErrorMessage] = useState<string | null>(null);

    const reconnect = async () => {
        setStatus("reconnecting");
        setErrorMessage(null);
        const { error } = await reauthenticateWithSupabase();
        if (error) {
            setStatus("error");
            setErrorMessage(error.message || "Unable to reconnect. Please sign out and sign back in.");
        } else {
            setStatus("idle");
        }
    };

    // Auto-attempt on mount using the live Supabase session
    useEffect(() => { reconnect(); }, []);

    return (
        <div className={`rounded-2xl border border-red-200 bg-red-50 p-6 shadow-sm ${className}`}>
            <div className="flex items-start gap-4">
                <div className="rounded-2xl bg-white p-3 text-red-600 shadow">
                    <ShieldAlert size={24} />
                </div>
                <div className="flex-1 space-y-4">
                    <div>
                        <p className="text-sm uppercase tracking-[0.3em] text-red-500">Session notice</p>
                        <h2 className="mt-1 text-lg font-semibold text-red-900">
                            {status === "reconnecting" ? "Reconnecting…" : "Session token expired"}
                        </h2>
                        <p className="mt-2 text-sm text-red-800">
                            {status === "reconnecting"
                                ? "Refreshing your backend session automatically."
                                : activeRole === "doctor"
                                ? "Your doctor API token has expired. Click below to refresh it without leaving the dashboard."
                                : "Your patient sync token has expired. Click below to refresh it."}
                        </p>
                        {user?.email && (
                            <p className="mt-2 text-xs text-red-700/80">Signed in as {user.email}</p>
                        )}
                    </div>

                    {status === "error" && (
                        <div className="rounded-xl border border-red-300 bg-white/80 px-3 py-2 text-sm text-red-700">
                            {errorMessage}
                        </div>
                    )}

                    {status !== "reconnecting" && (
                        <button
                            type="button"
                            onClick={reconnect}
                            className="flex items-center gap-2 rounded-xl bg-red-600 px-4 py-2 text-sm font-semibold text-white transition hover:bg-red-700"
                        >
                            <RefreshCw size={15} />
                            Retry reconnect
                        </button>
                    )}

                    {status === "reconnecting" && (
                        <div className="flex items-center gap-2 text-sm text-red-700">
                            <Loader2 size={15} className="animate-spin" />
                            Reconnecting automatically…
                        </div>
                    )}

                    <div className="flex flex-wrap items-center gap-3 text-xs text-red-800">
                        <span>Prefer a clean restart?</span>
                        <button
                            type="button"
                            onClick={logout}
                            className="inline-flex items-center gap-1 font-semibold text-red-700 underline decoration-dotted underline-offset-4"
                        >
                            <LogOut size={14} /> Log out instead
                        </button>
                    </div>
                </div>
            </div>
        </div>
    );
}
