"use client";

import { useState, useEffect } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import { useAuth } from "@/contexts/AuthContext";
import { ArrowRight, Mail, Lock, Stethoscope, User2, Eye, EyeOff, Activity, ShieldCheck } from "lucide-react";

function LogoMark() {
    return (
        <svg width="32" height="32" viewBox="0 0 96 96" fill="none" aria-hidden="true">
            <defs>
                <linearGradient id="lp1" x1="0%" y1="0%" x2="100%" y2="100%">
                    <stop offset="0%" stopColor="#C65A1E"/>
                    <stop offset="100%" stopColor="#E07B39"/>
                </linearGradient>
                <linearGradient id="lp2" x1="0%" y1="0%" x2="100%" y2="100%">
                    <stop offset="0%" stopColor="#E07B39"/>
                    <stop offset="100%" stopColor="#C65A1E"/>
                </linearGradient>
                <radialGradient id="lg" cx="50%" cy="50%" r="50%">
                    <stop offset="0%" stopColor="#C65A1E" stopOpacity=".22"/>
                    <stop offset="100%" stopColor="#C65A1E" stopOpacity="0"/>
                </radialGradient>
            </defs>
            <circle cx="48" cy="48" r="44" fill="url(#lg)"/>
            <path d="M 20 48 C 20 24, 36 14, 52 20 C 40 30, 30 36, 20 48 Z" fill="url(#lp1)" opacity=".95"/>
            <path d="M 20 48 C 20 72, 36 82, 52 76 C 40 66, 30 60, 20 48 Z" fill="url(#lp2)" opacity=".85"/>
            <circle cx="20" cy="48" r="3.5" fill="#FAF7F2"/>
        </svg>
    );
}

function GoogleIcon() {
    return (
        <svg viewBox="0 0 24 24" className="h-[18px] w-[18px] flex-shrink-0" aria-hidden="true">
            <path d="M22.56 12.25c0-.78-.07-1.53-.2-2.25H12v4.26h5.92c-.26 1.37-1.04 2.53-2.21 3.31v2.77h3.57c2.08-1.92 3.28-4.74 3.28-8.09z" fill="#4285F4"/>
            <path d="M12 23c2.97 0 5.46-.98 7.28-2.66l-3.57-2.77c-.98.66-2.23 1.06-3.71 1.06-2.86 0-5.29-1.93-6.16-4.53H2.18v2.84C3.99 20.53 7.7 23 12 23z" fill="#34A853"/>
            <path d="M5.84 14.09c-.22-.66-.35-1.36-.35-2.09s.13-1.43.35-2.09V7.07H2.18C1.43 8.55 1 10.22 1 12s.43 3.45 1.18 4.93l3.66-2.84z" fill="#FBBC05"/>
            <path d="M12 5.38c1.62 0 3.06.56 4.21 1.64l3.15-3.15C17.45 2.09 14.97 1 12 1 7.7 1 3.99 3.47 2.18 7.07l3.66 2.84c.87-2.6 3.3-4.53 6.16-4.53z" fill="#EA4335"/>
        </svg>
    );
}

function CheckCircleIcon() {
    return (
        <svg className="w-4 h-4 text-white flex-shrink-0" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={3}>
            <polyline points="20 6 9 17 4 12" />
        </svg>
    );
}

const roleOptions: Array<{ key: "doctor" | "patient"; label: string; description: string }> = [
    {
        key: "doctor",
        label: "Doctor Portal",
        description: "Review patients, assign diets, audit.",
    },
    {
        key: "patient",
        label: "Patient Portal",
        description: "View prescriptions and daily plans.",
    },
];

const stepsData = {
    doctor: {
        label: "How it works — Doctor",
        steps: [
            { no: "01", title: "Admin onboards your account", desc: "Your clinic administrator registers you and issues your login credentials." },
            { no: "02", title: "Link patient records", desc: "Enter a patient's RC code to connect their health profile to your portal." },
            { no: "03", title: "Prescribe & monitor", desc: "Build dosha-aligned diet plans, prescribe, and track patient adherence in real time." },
        ],
    },
    patient: {
        label: "How it works — Patient",
        steps: [
            { no: "01", title: "Create your account", desc: "Register with your details to receive a unique, shareable RC patient code." },
            { no: "02", title: "Share your RC code", desc: "Provide your RC code to your Ayurvedic doctor so they can link your health record." },
            { no: "03", title: "Follow your personalised plan", desc: "View your doctor's prescribed diet plan, log daily wellness, and track your progress." },
        ],
    },
};

export default function LoginPage() {
    const [email, setEmail] = useState("");
    const [password, setPassword] = useState("");
    const [error, setError] = useState("");
    const [loading, setLoading] = useState(false);
    const [activeRole, setActiveRole] = useState<"doctor" | "patient">("doctor");
    const [showPassword, setShowPassword] = useState(false);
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

    const { label: stepsLabel, steps } = stepsData[activeRole];
    const submitText = activeRole === "doctor" ? "Enter Doctor Portal" : "Enter Patient Portal";

    return (
        <div className="min-h-screen bg-[#dce8e0] flex items-center justify-center p-4 sm:p-6 font-sans">
            <div
                className="w-full max-w-[880px] rounded-[20px] overflow-hidden grid lg:grid-cols-[1.05fr,0.95fr]"
                style={{ boxShadow: "0 32px 80px rgba(14,45,30,.28), 0 8px 24px rgba(14,45,30,.14)" }}
            >

                {/* ── LEFT PANEL ── */}
                <div className="bg-[#0b2c1e] p-9 sm:p-10 flex flex-col relative overflow-hidden min-h-[480px]">
                    {/* Decorative glows */}
                    <div
                        className="absolute -top-20 -right-20 w-[280px] h-[280px] rounded-full pointer-events-none"
                        style={{ background: "radial-gradient(circle, rgba(251,191,36,.16) 0%, transparent 60%)" }}
                        aria-hidden="true"
                    />
                    <div
                        className="absolute -bottom-16 -left-10 w-[200px] h-[200px] rounded-full pointer-events-none"
                        style={{ background: "radial-gradient(circle, rgba(45,140,82,.2) 0%, transparent 60%)" }}
                        aria-hidden="true"
                    />

                    {/* Brand */}
                    <div className="flex items-center gap-3 mb-10 relative z-10">
                        <LogoMark />
                        <span
                            className="font-serif font-bold text-[22px] tracking-[-0.025em] leading-none"
                            style={{ color: "#F5F2EC" }}
                        >
                            Rasa<span style={{ color: "#C65A1E" }}>Care</span>
                        </span>
                    </div>

                    {/* Hero text */}
                    <div className="mb-7 relative z-10">
                        <div className="inline-flex items-center gap-1.5 rounded-full px-3 py-1 mb-3 text-[10px] font-bold uppercase tracking-[0.12em] text-amber-200 border border-amber-300/25 bg-amber-300/10">
                            <Activity size={10} />
                            Secure Ayurvedic Access
                        </div>
                        <h1 className="font-serif font-bold text-[28px] sm:text-[30px] leading-[1.12] text-[#fff8ef] mb-2.5">
                            Choose your<br />portal to <span className="text-amber-400">continue.</span>
                        </h1>
                        <p className="text-[13px] text-[#d8f0e0]/62 leading-relaxed max-w-[280px]">
                            A precision clinical platform fusing classical Ayurvedic wisdom with modern AI-driven nutrition science.
                        </p>
                    </div>

                    {/* Steps */}
                    <p className="text-[10px] font-bold uppercase tracking-[0.1em] text-white/32 mb-3 relative z-10">
                        {stepsLabel}
                    </p>
                    <div className="flex flex-col gap-2 relative z-10 flex-1 animate-fade-up">
                        {steps.map((step) => (
                            <div
                                key={step.no}
                                className="flex gap-3.5 items-start p-3.5 rounded-xl border transition-colors hover:bg-white/[0.07]"
                                style={{ background: "rgba(255,255,255,0.045)", borderColor: "rgba(255,255,255,0.08)" }}
                            >
                                <div
                                    className="w-[26px] h-[26px] flex-shrink-0 rounded-[7px] flex items-center justify-center font-mono text-[11px] font-bold text-amber-400"
                                    style={{ background: "rgba(251,191,36,0.15)", border: "1px solid rgba(251,191,36,0.3)" }}
                                >
                                    {step.no}
                                </div>
                                <div>
                                    <p className="text-[12px] font-semibold text-white mb-0.5">{step.title}</p>
                                    <p className="text-[11px] text-white/42 leading-[1.45]">{step.desc}</p>
                                </div>
                            </div>
                        ))}
                    </div>

                    {/* Footer */}
                    <div
                        className="mt-6 pt-5 flex items-center gap-2 text-[11px] text-white/28 relative z-10"
                        style={{ borderTop: "1px solid rgba(255,255,255,0.07)" }}
                    >
                        <ShieldCheck size={12} className="text-white/35" />
                        End-to-end encrypted ·&nbsp;
                        <span className="text-amber-400/55">Privacy Policy</span>
                    </div>
                </div>

                {/* ── RIGHT PANEL ── */}
                <div className="bg-white p-8 sm:p-9 flex flex-col">
                    <h2 className="font-serif font-bold text-[22px] text-gray-900 mb-1">Welcome back</h2>
                    <p className="text-[13px] text-gray-500 mb-5 leading-relaxed">
                        Sign in to your RasaCare portal to continue.
                    </p>

                    {/* Role toggle */}
                    <div className="grid grid-cols-2 gap-2 mb-5">
                        {roleOptions.map((option) => {
                            const isActive = activeRole === option.key;
                            return (
                                <button
                                    key={option.key}
                                    type="button"
                                    onClick={() => setActiveRole(option.key)}
                                    className={`border-[1.5px] rounded-xl p-3 text-left transition-all flex gap-2.5 items-start ${
                                        isActive
                                            ? "border-[#224d39] bg-green-50 shadow-[0_0_0_3px_rgba(34,77,57,.1)]"
                                            : "border-gray-200 bg-white hover:border-emerald-200 hover:bg-green-50/40"
                                    }`}
                                >
                                    <div className={`w-[30px] h-[30px] rounded-[8px] flex-shrink-0 flex items-center justify-center transition-colors ${isActive ? "bg-[#224d39] text-white" : "bg-gray-100 text-gray-500"}`}>
                                        {option.key === "doctor"
                                            ? <Stethoscope size={15} />
                                            : <User2 size={15} />
                                        }
                                    </div>
                                    <div className="flex-1 min-w-0">
                                        <p className="text-[13px] font-semibold text-gray-900">{option.label}</p>
                                        <p className="text-[11px] text-gray-400 mt-0.5 leading-snug">{option.description}</p>
                                    </div>
                                    {isActive && (
                                        <div className="w-5 h-5 rounded-full bg-[#224d39] flex items-center justify-center flex-shrink-0 mt-0.5">
                                            <CheckCircleIcon />
                                        </div>
                                    )}
                                </button>
                            );
                        })}
                    </div>

                    {/* Form */}
                    <form className="flex flex-col gap-3.5" onSubmit={handleLogin}>
                        {/* Email */}
                        <div>
                            <label className="block text-[12px] font-semibold text-gray-700 mb-1.5">Email address</label>
                            <div className="relative">
                                <Mail className="absolute left-3 top-1/2 -translate-y-1/2 w-[15px] h-[15px] text-gray-400 pointer-events-none" />
                                <input
                                    type="email"
                                    required
                                    className="w-full h-11 pl-[38px] pr-3.5 border-[1.5px] border-gray-200 rounded-[10px] text-[14px] text-gray-900 bg-gray-50 transition-all focus:border-[#224d39] focus:bg-white focus:shadow-[0_0_0_3px_rgba(34,77,57,.1)] focus:outline-none placeholder:text-gray-300"
                                    placeholder="you@rasacare.com"
                                    value={email}
                                    onChange={(e) => setEmail(e.target.value)}
                                />
                            </div>
                        </div>

                        {/* Password */}
                        <div>
                            <label className="block text-[12px] font-semibold text-gray-700 mb-1.5">Password</label>
                            <div className="relative">
                                <Lock className="absolute left-3 top-1/2 -translate-y-1/2 w-[15px] h-[15px] text-gray-400 pointer-events-none" />
                                <input
                                    type={showPassword ? "text" : "password"}
                                    required
                                    className="w-full h-11 pl-[38px] pr-10 border-[1.5px] border-gray-200 rounded-[10px] text-[14px] text-gray-900 bg-gray-50 transition-all focus:border-[#224d39] focus:bg-white focus:shadow-[0_0_0_3px_rgba(34,77,57,.1)] focus:outline-none placeholder:text-gray-300"
                                    placeholder="••••••••"
                                    value={password}
                                    onChange={(e) => setPassword(e.target.value)}
                                />
                                <button
                                    type="button"
                                    onClick={() => setShowPassword(!showPassword)}
                                    className="absolute right-3 top-1/2 -translate-y-1/2 text-gray-400 hover:text-gray-600 p-0.5"
                                    tabIndex={-1}
                                    aria-label={showPassword ? "Hide password" : "Show password"}
                                >
                                    {showPassword ? <EyeOff size={15} /> : <Eye size={15} />}
                                </button>
                            </div>
                        </div>

                        {error && (
                            <div className="rounded-[10px] border border-red-200 bg-red-50 px-3.5 py-2.5 text-[13px] text-red-700">
                                {error}
                            </div>
                        )}

                        {/* Submit */}
                        <button
                            type="submit"
                            disabled={loading}
                            className="h-12 bg-[#224d39] text-white border-0 rounded-xl font-bold text-[14px] flex items-center justify-center gap-2 transition-all hover:-translate-y-px hover:bg-[#1b3c2c] hover:shadow-[0_6px_18px_rgba(34,77,57,.32)] shadow-[0_4px_12px_rgba(34,77,57,.25)] disabled:opacity-70 disabled:cursor-not-allowed disabled:transform-none mt-0.5"
                        >
                            {loading ? "Checking credentials…" : submitText}
                            <ArrowRight size={16} />
                        </button>

                        {/* Divider */}
                        <div className="flex items-center gap-2.5 my-0.5">
                            <div className="h-px flex-1 bg-gray-100" />
                            <span className="text-[11px] text-gray-300 font-medium">or continue with</span>
                            <div className="h-px flex-1 bg-gray-100" />
                        </div>

                        {/* Google */}
                        <button
                            type="button"
                            onClick={handleGoogleLogin}
                            disabled={googleLoading}
                            className="h-11 bg-white border-[1.5px] border-gray-200 rounded-xl font-medium text-[13px] text-gray-700 flex items-center justify-center gap-2.5 transition-all hover:border-gray-300 hover:bg-gray-50 hover:shadow-[0_1px_6px_rgba(0,0,0,.06)] disabled:opacity-70 disabled:cursor-not-allowed"
                        >
                            <GoogleIcon />
                            {googleLoading ? "Redirecting…" : "Continue with Google"}
                        </button>
                    </form>

                    {/* Hint box */}
                    <div
                        className="mt-4 p-3 rounded-[10px] border-[1.5px] border-dashed border-gray-200 bg-gray-50 flex gap-2.5 items-start"
                    >
                        {activeRole === "doctor"
                            ? <Stethoscope size={15} className="text-[#224d39] flex-shrink-0 mt-px" />
                            : <User2 size={15} className="text-[#224d39] flex-shrink-0 mt-px" />
                        }
                        <div className="text-[12px] text-gray-500 leading-relaxed">
                            {activeRole === "doctor" ? (
                                "Doctors are onboarded by the clinic admin. Use your issued credentials to sign in."
                            ) : (
                                <>
                                    New patient? Create your secure profile and receive a patient code.{" "}
                                    <Link href="/register" className="text-[#224d39] font-semibold hover:underline">
                                        Create account →
                                    </Link>
                                </>
                            )}
                        </div>
                    </div>

                    <p className="text-center text-[12px] text-gray-400 mt-4">
                        Don&apos;t have an account?{" "}
                        <Link href="/register" className="text-[#224d39] font-semibold hover:underline">
                            Register here
                        </Link>
                    </p>
                </div>
            </div>
        </div>
    );
}
