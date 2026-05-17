"use client";

import { useState } from "react";
import { useAuth } from "@/contexts/AuthContext";
import { ShieldAlert, Lock, Loader2, LogOut } from "lucide-react";

interface BackendReconnectCardProps {
    role?: "doctor" | "patient";
    className?: string;
}

const titles: Record<string, string> = {
    doctor: "Reconnect your backend session",
    patient: "Reconnect your patient sync",
};

const descriptions: Record<string, string> = {
    doctor: "For security, the doctor API token expires whenever the backend restarts or after long idle periods. Re-enter your password to mint a fresh token without leaving the dashboard.",
    patient: "For security, the patient API token expires periodically. Re-enter your password to keep prescriptions, logs, and diet plans in sync.",
};

export function BackendReconnectCard({ role: overrideRole, className = "" }: BackendReconnectCardProps) {
    const { reauthenticateBackend, logout, user, role } = useAuth();
    const activeRole = overrideRole ?? role ?? "doctor";
    const [password, setPassword] = useState("");
    const [status, setStatus] = useState<"idle" | "loading" | "error">("idle");
    const [errorMessage, setErrorMessage] = useState<string | null>(null);

    const handleReconnect = async (event: React.FormEvent) => {
        event.preventDefault();
        if (!password.trim() || status === "loading") {
            return;
        }

        setStatus("loading");
        setErrorMessage(null);

        const { error } = await reauthenticateBackend(password.trim());
        if (error) {
            setStatus("error");
            setErrorMessage(error.message || "Unable to reconnect backend access.");
            return;
        }

        setPassword("");
        setStatus("idle");
    };

    const title = titles[activeRole] ?? titles.doctor;
    const description = descriptions[activeRole] ?? descriptions.doctor;

    return (
        <div className={`rounded-2xl border border-red-200 bg-red-50 p-6 shadow-sm ${className}`}>
            <div className="flex items-start gap-4">
                <div className="rounded-2xl bg-white p-3 text-red-600 shadow">
                    <ShieldAlert size={24} />
                </div>
                <div className="flex-1 space-y-4">
                    <div>
                        <p className="text-sm uppercase tracking-[0.3em] text-red-500">Security notice</p>
                        <h2 className="mt-1 text-lg font-semibold text-red-900">{title}</h2>
                        <p className="mt-2 text-sm text-red-800">{description}</p>
                        {user?.email && (
                            <p className="mt-2 text-xs text-red-700/80">Signed in as {user.email}</p>
                        )}
                    </div>

                    <form className="space-y-3" onSubmit={handleReconnect}>
                        <div>
                            <label className="text-sm font-medium text-red-900">RasaCare password</label>
                            <div className="relative mt-1">
                                <Lock size={16} className="absolute left-3 top-1/2 -translate-y-1/2 text-red-400" />
                                <input
                                    type="password"
                                    required
                                    className="w-full rounded-xl border border-red-200 bg-white/80 py-2 pl-9 pr-3 text-sm text-red-900 placeholder-red-300 focus:border-red-400 focus:outline-none focus:ring-2 focus:ring-red-200"
                                    placeholder="Enter password to reconnect"
                                    value={password}
                                    onChange={(event) => setPassword(event.target.value)}
                                />
                            </div>
                        </div>

                        {errorMessage && (
                            <div className="rounded-xl border border-red-300 bg-white/80 px-3 py-2 text-sm text-red-700">
                                {errorMessage}
                            </div>
                        )}

                        <button
                            type="submit"
                            disabled={!password.trim() || status === "loading"}
                            className="flex w-full items-center justify-center gap-2 rounded-xl bg-red-600 px-4 py-2 text-sm font-semibold text-white transition hover:bg-red-700 disabled:cursor-not-allowed disabled:opacity-70"
                        >
                            {status === "loading" ? (
                                <>
                                    <Loader2 size={16} className="animate-spin" />
                                    Reconnecting…
                                </>
                            ) : (
                                "Reconnect backend access"
                            )}
                        </button>
                    </form>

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
