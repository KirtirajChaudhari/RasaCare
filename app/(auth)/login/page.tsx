"use client";

import { useState, useEffect } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import { useAuth } from "@/contexts/AuthContext";
import { ShieldCheck, Stethoscope, User2, ArrowRight } from "lucide-react";

function GoogleIcon() {
    return (
        <svg viewBox="0 0 24 24" className="h-5 w-5" aria-hidden="true">
            <path d="M22.56 12.25c0-.78-.07-1.53-.2-2.25H12v4.26h5.92c-.26 1.37-1.04 2.53-2.21 3.31v2.77h3.57c2.08-1.92 3.28-4.74 3.28-8.09z" fill="#4285F4"/>
            <path d="M12 23c2.97 0 5.46-.98 7.28-2.66l-3.57-2.77c-.98.66-2.23 1.06-3.71 1.06-2.86 0-5.29-1.93-6.16-4.53H2.18v2.84C3.99 20.53 7.7 23 12 23z" fill="#34A853"/>
            <path d="M5.84 14.09c-.22-.66-.35-1.36-.35-2.09s.13-1.43.35-2.09V7.07H2.18C1.43 8.55 1 10.22 1 12s.43 3.45 1.18 4.93l3.66-2.84z" fill="#FBBC05"/>
            <path d="M12 5.38c1.62 0 3.06.56 4.21 1.64l3.15-3.15C17.45 2.09 14.97 1 12 1 7.7 1 3.99 3.47 2.18 7.07l3.66 2.84c.87-2.6 3.3-4.53 6.16-4.53z" fill="#EA4335"/>
        </svg>
    );
}

const roleOptions: Array<{ key: "doctor" | "patient"; label: string; description: string }> = [
    {
        key: "doctor",
        label: "Doctor Portal",
        description: "Review patients, assign diets, and audit progress.",
    },
    {
        key: "patient",
        label: "Patient Portal",
        description: "Sign in to view prescriptions and daily plans.",
    },
];

export default function LoginPage() {
    const [email, setEmail] = useState("");
    const [password, setPassword] = useState("");
    const [error, setError] = useState("");
    const [loading, setLoading] = useState(false);
    const [activeRole, setActiveRole] = useState<"doctor" | "patient">("doctor");

    const [googleLoading, setGoogleLoading] = useState(false);
    const [mounted, setMounted] = useState(false);
    const router = useRouter();
    const { user, login, signInWithGoogle, role } = useAuth();

    useEffect(() => {
        setMounted(true);
        if (user && role) {
            router.push(role === "doctor" ? "/doctor/dashboard" : "/patient/dashboard");
        }
    }, [user, role, router]);

    const handleGoogleLogin = async () => {
        setError("");
        setGoogleLoading(true);
        try {
            const { error } = await signInWithGoogle(activeRole);
            if (error) throw error;
            // Redirect is handled by signInWithGoogle (browser navigates to Google)
        } catch (err: any) {
            setError(err.message || "Failed to start Google sign-in");
            setGoogleLoading(false);
        }
    };

    const handleLogin = async (e: React.FormEvent<HTMLFormElement>) => {
        e.preventDefault();
        setError("");
        setLoading(true);

        try {
            const { error } = await login(email, password, activeRole);
            if (error) throw error;
        } catch (err: any) {
            setError(err.message || "Failed to sign in");
        } finally {
            setLoading(false);
        }
    };

    if (!mounted) return null;

    return (
        <div className="min-h-screen bg-[#0c3c2e] text-white">
            <div className="mx-auto flex min-h-screen max-w-6xl flex-col justify-center px-6 py-16">
                <div className="grid gap-10 lg:grid-cols-[1.1fr,0.9fr]">
                    <div className="space-y-6">
                        <div className="flex items-center gap-3 text-amber-200">
                            <ShieldCheck size={28} />
                            <p className="text-sm uppercase tracking-[0.4em]">Secure Ayurvedic Access</p>
                        </div>
                        <h1 className="text-4xl font-semibold leading-tight text-[#fff8ef]">
                            Choose your RasaCare portal to continue.
                        </h1>
                        <div className="rounded-3xl border border-white/20 bg-white/10 p-6 backdrop-blur">
                            <p className="text-sm text-amber-100">Step Guide</p>
                            <ol className="mt-4 space-y-3 text-sm text-white/90">
                                <li>1. Patients create accounts and receive a shareable RC code.</li>
                                <li>2. Doctors sign in, enter the patient code, and link the record.</li>
                                <li>3. Diet plans, logs, and prescriptions stay synced automatically.</li>
                            </ol>
                        </div>
                    </div>

                    <div className="rounded-3xl bg-white/95 p-8 text-gray-900 shadow-2xl">
                        <div className="mb-6 grid grid-cols-2 gap-3">
                            {roleOptions.map((option) => (
                                <button
                                    key={option.key}
                                    type="button"
                                    onClick={() => setActiveRole(option.key)}
                                    className={`rounded-2xl border px-4 py-4 text-left transition ${
                                        activeRole === option.key
                                            ? "border-green-600 bg-green-50"
                                            : "border-gray-200 bg-white"
                                    }`}
                                >
                                    <p className="text-sm font-semibold text-gray-900">{option.label}</p>
                                    <p className="text-xs text-gray-500">{option.description}</p>
                                </button>
                            ))}
                        </div>

                        <form className="space-y-5" onSubmit={handleLogin}>
                            <div>
                                <label className="block text-sm font-medium text-gray-700">Email address</label>
                                <input
                                    type="email"
                                    required
                                    className="mt-1 block w-full rounded-xl border border-gray-300 px-4 py-3 text-sm shadow-sm focus:border-green-600 focus:outline-none focus:ring-2 focus:ring-green-100"
                                    placeholder="you@rasacare.com"
                                    value={email}
                                    onChange={(e) => setEmail(e.target.value)}
                                />
                            </div>
                            <div>
                                <label className="block text-sm font-medium text-gray-700">Password</label>
                                <input
                                    type="password"
                                    required
                                    className="mt-1 block w-full rounded-xl border border-gray-300 px-4 py-3 text-sm shadow-sm focus:border-green-600 focus:outline-none focus:ring-2 focus:ring-green-100"
                                    placeholder="••••••••"
                                    value={password}
                                    onChange={(e) => setPassword(e.target.value)}
                                />
                            </div>

                            {error && (
                                <div className="rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
                                    {error}
                                </div>
                            )}

                            <button
                                type="submit"
                                disabled={loading}
                                className="flex w-full items-center justify-center gap-2 rounded-2xl bg-[#224d39] px-6 py-3 text-sm font-semibold text-white transition hover:bg-[#1b3c2c] disabled:cursor-not-allowed disabled:opacity-70"
                            >
                                {loading ? "Checking credentials..." : `Enter ${activeRole === "doctor" ? "Doctor" : "Patient"} Portal`}
                                <ArrowRight size={18} />
                            </button>

                            <div className="flex items-center gap-3">
                                <div className="h-px flex-1 bg-gray-200" />
                                <span className="text-xs text-gray-400">or</span>
                                <div className="h-px flex-1 bg-gray-200" />
                            </div>

                            <button
                                type="button"
                                onClick={handleGoogleLogin}
                                disabled={googleLoading}
                                className="flex w-full items-center justify-center gap-3 rounded-2xl border border-gray-300 bg-white px-6 py-3 text-sm font-medium text-gray-700 shadow-sm transition hover:bg-gray-50 disabled:cursor-not-allowed disabled:opacity-70"
                            >
                                <GoogleIcon />
                                {googleLoading ? "Redirecting…" : "Continue with Google"}
                            </button>
                        </form>

                        <div className="mt-6 rounded-2xl border border-dashed border-gray-200 px-4 py-4 text-sm text-gray-600">
                            {activeRole === "doctor" ? (
                                <p className="flex items-center gap-2">
                                    <Stethoscope size={16} className="text-green-600" />
                                    Doctors are onboarded by the clinic admin. Use your issued credentials.
                                </p>
                            ) : (
                                <div className="space-y-2">
                                    <p className="flex items-center gap-2">
                                        <User2 size={16} className="text-green-600" />
                                        New patient? Create your secure profile and receive a patient code.
                                    </p>
                                    <Link href="/register" className="text-sm font-semibold text-green-700">
                                        Create patient account →
                                    </Link>
                                </div>
                            )}
                        </div>
                    </div>
                </div>
            </div>
        </div>
    );
}
