"use client";

import { useEffect, useRef, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import HCaptcha from "@hcaptcha/react-hcaptcha";
import {
    ClipboardCheck, Eye, EyeOff, Lock, Mail, Phone, Sparkles,
    Stethoscope, User, User2, Calendar, ChevronDown,
} from "lucide-react";
import { useAuth } from "@/contexts/AuthContext";
import { generatePatientCode } from "@/lib/utils";

// ── Logo mark ──────────────────────────────────────────────────────────────
function LogoMark() {
    return (
        <svg width="32" height="32" viewBox="0 0 96 96" fill="none" aria-hidden="true">
            <defs>
                <linearGradient id="rp1" x1="0%" y1="0%" x2="100%" y2="100%">
                    <stop offset="0%" stopColor="#C65A1E"/>
                    <stop offset="100%" stopColor="#E07B39"/>
                </linearGradient>
                <linearGradient id="rp2" x1="0%" y1="0%" x2="100%" y2="100%">
                    <stop offset="0%" stopColor="#E07B39"/>
                    <stop offset="100%" stopColor="#C65A1E"/>
                </linearGradient>
                <radialGradient id="rg" cx="50%" cy="50%" r="50%">
                    <stop offset="0%" stopColor="#C65A1E" stopOpacity=".22"/>
                    <stop offset="100%" stopColor="#C65A1E" stopOpacity="0"/>
                </radialGradient>
            </defs>
            <circle cx="48" cy="48" r="44" fill="url(#rg)"/>
            <path d="M 20 48 C 20 24, 36 14, 52 20 C 40 30, 30 36, 20 48 Z" fill="url(#rp1)" opacity=".95"/>
            <path d="M 20 48 C 20 72, 36 82, 52 76 C 40 66, 30 60, 20 48 Z" fill="url(#rp2)" opacity=".85"/>
            <circle cx="20" cy="48" r="3.5" fill="#FAF7F2"/>
        </svg>
    );
}

// ── Field wrapper ───────────────────────────────────────────────────────────
function Field({
    label, icon: Icon, type = "text", value, onChange,
    placeholder, required, extra,
}: {
    label: string; icon: React.ElementType; type?: string;
    value: string; onChange: (v: string) => void;
    placeholder?: string; required?: boolean;
    extra?: React.ReactNode;
}) {
    return (
        <div>
            <label className="block text-[12px] font-semibold text-gray-500 uppercase tracking-[0.06em] mb-1.5">
                {label}
            </label>
            <div className="relative">
                <Icon
                    size={15}
                    className="absolute left-3.5 top-1/2 -translate-y-1/2 text-gray-350 pointer-events-none"
                    style={{ color: "#9ca3af" }}
                />
                <input
                    type={type}
                    required={required}
                    placeholder={placeholder}
                    value={value}
                    onChange={(e) => onChange(e.target.value)}
                    className="h-11 w-full rounded-xl border-[1.5px] border-gray-200 pl-[38px] pr-4 text-[13.5px] text-gray-800 placeholder:text-gray-350 transition-all outline-none"
                    style={{ color: "#1f2937" }}
                    onFocus={(e) => {
                        e.currentTarget.style.borderColor = "#224d39";
                        e.currentTarget.style.boxShadow = "0 0 0 3px rgba(34,77,57,.08)";
                    }}
                    onBlur={(e) => {
                        e.currentTarget.style.borderColor = "";
                        e.currentTarget.style.boxShadow = "";
                    }}
                />
                {extra}
            </div>
        </div>
    );
}

// ── Step cards used in left panel ──────────────────────────────────────────
const steps = [
    {
        no: "01",
        title: "Choose your role",
        desc: "Select Doctor or Patient — we tailor the form and portal access to match.",
    },
    {
        no: "02",
        title: "Complete your profile",
        desc: "Patients receive a secure RC code to share with their practitioner after signup.",
    },
    {
        no: "03",
        title: "Start your journey",
        desc: "Doctors link patients via RC codes. Prescriptions and diet plans stay in sync.",
    },
];

export default function RegisterPage() {
    const hcaptchaSiteKey = process.env.NEXT_PUBLIC_HCAPTCHA_SITE_KEY;
    const captchaRef = useRef<HCaptcha>(null);

    const [name,            setName]            = useState("");
    const [email,           setEmail]           = useState("");
    const [phone,           setPhone]           = useState("");
    const [dob,             setDob]             = useState("");
    const [gender,          setGender]          = useState("");
    const [password,        setPassword]        = useState("");
    const [confirmPassword, setConfirmPassword] = useState("");
    const [showPassword,    setShowPassword]    = useState(false);
    const [showConfirm,     setShowConfirm]     = useState(false);
    const [error,           setError]           = useState("");
    const [loading,         setLoading]         = useState(false);
    const [successCode,     setSuccessCode]     = useState<string | null>(null);
    const [selectedRole,    setSelectedRole]    = useState<"patient" | "doctor">("patient");
    const [captchaToken,    setCaptchaToken]    = useState("");
    const [mounted,         setMounted]         = useState(false);

    const router = useRouter();
    const { user, register, role: authRole } = useAuth();

    useEffect(() => {
        setMounted(true);
        if (user && authRole) {
            router.push(authRole === "doctor" ? "/doctor/dashboard" : "/patient/dashboard");
        }
    }, [user, authRole, router]);

    const handleRegister = async (e: React.FormEvent) => {
        e.preventDefault();
        setError("");
        setSuccessCode(null);

        if (password !== confirmPassword) {
            setError("Passwords do not match");
            return;
        }
        if (password.length < 6) {
            setError("Password must be at least 6 characters");
            return;
        }
        if (selectedRole === "patient" && !phone.trim()) {
            setError("Phone number is required for patient accounts");
            return;
        }
        if (selectedRole === "patient" && (!dob || !gender)) {
            setError("DOB and gender are required for patient accounts");
            return;
        }
        if (!hcaptchaSiteKey) {
            setError("CAPTCHA is not configured. Set NEXT_PUBLIC_HCAPTCHA_SITE_KEY in the frontend environment.");
            return;
        }
        if (!captchaToken) {
            setError("Complete the CAPTCHA challenge before creating an account");
            return;
        }

        const patientCode = selectedRole === "patient" ? generatePatientCode() : null;
        setLoading(true);

        try {
            const metadata: Record<string, unknown> = { role: selectedRole };
            if (phone) metadata.phone = phone;
            if (patientCode) {
                metadata.patient_code = patientCode;
                metadata.dob = dob;
                metadata.gender = gender;
            }

            const { error } = await register(email, password, name, metadata, captchaToken);
            if (error) throw error;

            if (patientCode) setSuccessCode(patientCode);

            setName(""); setEmail(""); setPhone("");
            setDob(""); setGender("");
            setPassword(""); setConfirmPassword("");
        } catch (err: unknown) {
            setError((err as Error).message || "Failed to register");
            setSuccessCode(null);
        } finally {
            setCaptchaToken("");
            captchaRef.current?.resetCaptcha();
            setLoading(false);
        }
    };

    if (!mounted) return null;

    return (
        <div className="min-h-screen flex font-sans" style={{ background: "#0b2c1e" }}>

            {/* ── Left panel ─────────────────────────────────────────────────── */}
            <div
                className="hidden lg:flex flex-col justify-between w-[420px] xl:w-[460px] flex-shrink-0 relative overflow-hidden"
                style={{ background: "#0b2c1e", padding: "48px 44px" }}
            >
                {/* Glow orbs */}
                <div aria-hidden="true" className="pointer-events-none absolute inset-0">
                    <div
                        className="absolute -top-24 -right-16 w-[340px] h-[340px] rounded-full"
                        style={{ background: "radial-gradient(circle, rgba(198,90,30,.15) 0%, transparent 62%)" }}
                    />
                    <div
                        className="absolute bottom-[-80px] left-[-60px] w-[280px] h-[280px] rounded-full"
                        style={{ background: "radial-gradient(circle, rgba(34,77,57,.18) 0%, transparent 60%)" }}
                    />
                </div>

                {/* Brand */}
                <div className="relative z-10">
                    <div className="flex items-center gap-3 mb-10">
                        <LogoMark />
                        <span
                            className="font-serif font-bold text-[22px] tracking-[-0.025em] leading-none"
                            style={{ color: "#F5F2EC" }}
                        >
                            Rasa<span style={{ color: "#C65A1E" }}>Care</span>
                        </span>
                    </div>

                    <h1
                        className="font-serif font-bold text-[34px] leading-[1.1] tracking-[-0.025em] mb-3"
                        style={{ color: "#F5F2EC" }}
                    >
                        Create your<br/>
                        <em style={{ color: "#C65A1E", fontStyle: "italic" }}>account.</em>
                    </h1>
                    <p className="text-[14px] leading-relaxed mb-10" style={{ color: "rgba(245,242,236,.45)" }}>
                        Join RasaCare — the Ayurvedic clinical intelligence platform for practitioners and patients.
                    </p>

                    {/* Step cards */}
                    <div className="flex flex-col gap-3">
                        {steps.map((step) => (
                            <div
                                key={step.no}
                                className="flex gap-3.5 items-start p-4 rounded-xl"
                                style={{
                                    background: "rgba(255,255,255,0.045)",
                                    border: "1px solid rgba(255,255,255,0.08)",
                                }}
                            >
                                <div
                                    className="w-[26px] h-[26px] flex-shrink-0 rounded-[7px] flex items-center justify-center font-mono text-[11px] font-bold"
                                    style={{
                                        color: "#FBBF24",
                                        background: "rgba(251,191,36,0.15)",
                                        border: "1px solid rgba(251,191,36,0.3)",
                                    }}
                                >
                                    {step.no}
                                </div>
                                <div>
                                    <p className="text-[13px] font-semibold mb-0.5" style={{ color: "rgba(245,242,236,.85)" }}>
                                        {step.title}
                                    </p>
                                    <p className="text-[12px] leading-relaxed" style={{ color: "rgba(245,242,236,.38)" }}>
                                        {step.desc}
                                    </p>
                                </div>
                            </div>
                        ))}
                    </div>
                </div>

                {/* Footer */}
                <div className="relative z-10 flex items-center gap-2.5 mt-8">
                    <div
                        className="w-7 h-7 rounded-lg flex items-center justify-center flex-shrink-0"
                        style={{ background: "rgba(251,191,36,.12)", border: "1px solid rgba(251,191,36,.25)" }}
                    >
                        <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="#FBBF24" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                            <path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/>
                        </svg>
                    </div>
                    <p className="text-[11px]" style={{ color: "rgba(245,242,236,.3)" }}>
                        End-to-end encrypted · HIPAA-aligned · Supabase RLS
                    </p>
                </div>
            </div>

            {/* ── Right panel ────────────────────────────────────────────────── */}
            <div className="flex-1 bg-white overflow-y-auto">
                <div className="max-w-[560px] mx-auto px-8 py-12">

                    {/* Mobile brand */}
                    <div className="flex items-center gap-2.5 mb-8 lg:hidden">
                        <LogoMark />
                        <span className="font-serif font-bold text-[20px] text-[#1b2b1f] tracking-[-0.02em]">
                            Rasa<span style={{ color: "#C65A1E" }}>Care</span>
                        </span>
                    </div>

                    <h2 className="font-serif font-bold text-[26px] text-[#1b2b1f] tracking-[-0.02em] mb-1">
                        Welcome to RasaCare
                    </h2>
                    <p className="text-[13px] text-gray-400 mb-7">
                        Select your portal and fill in your details below.
                    </p>

                    {/* Role toggle */}
                    <div className="grid grid-cols-2 gap-2.5 mb-7">
                        {(["patient", "doctor"] as const).map((role) => {
                            const active = selectedRole === role;
                            const Icon = role === "doctor" ? Stethoscope : User2;
                            return (
                                <button
                                    key={role}
                                    type="button"
                                    onClick={() => setSelectedRole(role)}
                                    className="relative flex items-center gap-3 px-4 py-3.5 rounded-xl text-left transition-all"
                                    style={{
                                        border: active ? "1.5px solid #224d39" : "1.5px solid #e5e7eb",
                                        background: active ? "rgba(34,77,57,.06)" : "#fff",
                                    }}
                                >
                                    <div
                                        className="w-8 h-8 rounded-lg flex items-center justify-center flex-shrink-0"
                                        style={{
                                            background: active ? "#224d39" : "#f3f4f6",
                                        }}
                                    >
                                        <Icon size={15} style={{ color: active ? "#fff" : "#6b7280" }}/>
                                    </div>
                                    <div>
                                        <p className="text-[13px] font-semibold capitalize" style={{ color: active ? "#1b2b1f" : "#374151" }}>
                                            {role === "doctor" ? "Doctor" : "Patient"}
                                        </p>
                                        <p className="text-[11px] text-gray-400 mt-0.5">
                                            {role === "doctor" ? "Practitioner portal" : "Health portal"}
                                        </p>
                                    </div>
                                    {active && (
                                        <div
                                            className="absolute top-2.5 right-2.5 w-5 h-5 rounded-full flex items-center justify-center"
                                            style={{ background: "#224d39" }}
                                        >
                                            <svg width="10" height="10" viewBox="0 0 12 12" fill="none">
                                                <path d="M2 6l3 3 5-5" stroke="#fff" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round"/>
                                            </svg>
                                        </div>
                                    )}
                                </button>
                            );
                        })}
                    </div>

                    {/* Registration form */}
                    <form onSubmit={handleRegister} className="space-y-4">

                        {/* Full name */}
                        <Field
                            label="Full name"
                            icon={User}
                            value={name}
                            onChange={setName}
                            placeholder="Aria Patel"
                            required
                        />

                        {/* Email + Phone row */}
                        <div className={selectedRole === "patient" ? "grid grid-cols-2 gap-3" : ""}>
                            <Field
                                label="Email address"
                                icon={Mail}
                                type="email"
                                value={email}
                                onChange={setEmail}
                                placeholder="you@example.com"
                                required
                            />
                            {selectedRole === "patient" && (
                                <Field
                                    label="Phone number"
                                    icon={Phone}
                                    type="tel"
                                    value={phone}
                                    onChange={setPhone}
                                    placeholder="+91 99999 12345"
                                    required
                                />
                            )}
                        </div>

                        {/* Patient-only: DOB + Gender */}
                        {selectedRole === "patient" && (
                            <div className="grid grid-cols-2 gap-3">
                                {/* DOB */}
                                <div>
                                    <label className="block text-[12px] font-semibold text-gray-500 uppercase tracking-[0.06em] mb-1.5">
                                        Date of birth
                                    </label>
                                    <div className="relative">
                                        <Calendar size={15} className="absolute left-3.5 top-1/2 -translate-y-1/2 pointer-events-none" style={{ color: "#9ca3af" }}/>
                                        <input
                                            type="date"
                                            required
                                            value={dob}
                                            onChange={(e) => setDob(e.target.value)}
                                            className="h-11 w-full rounded-xl border-[1.5px] border-gray-200 pl-[38px] pr-4 text-[13.5px] text-gray-800 outline-none transition-all"
                                            onFocus={(e) => {
                                                e.currentTarget.style.borderColor = "#224d39";
                                                e.currentTarget.style.boxShadow = "0 0 0 3px rgba(34,77,57,.08)";
                                            }}
                                            onBlur={(e) => {
                                                e.currentTarget.style.borderColor = "";
                                                e.currentTarget.style.boxShadow = "";
                                            }}
                                        />
                                    </div>
                                </div>

                                {/* Gender */}
                                <div>
                                    <label className="block text-[12px] font-semibold text-gray-500 uppercase tracking-[0.06em] mb-1.5">
                                        Gender
                                    </label>
                                    <div className="relative">
                                        <ChevronDown size={15} className="absolute right-3.5 top-1/2 -translate-y-1/2 pointer-events-none" style={{ color: "#9ca3af" }}/>
                                        <select
                                            required
                                            value={gender}
                                            onChange={(e) => setGender(e.target.value)}
                                            className="h-11 w-full rounded-xl border-[1.5px] border-gray-200 px-4 text-[13.5px] text-gray-800 appearance-none outline-none transition-all bg-white"
                                            onFocus={(e) => {
                                                e.currentTarget.style.borderColor = "#224d39";
                                                e.currentTarget.style.boxShadow = "0 0 0 3px rgba(34,77,57,.08)";
                                            }}
                                            onBlur={(e) => {
                                                e.currentTarget.style.borderColor = "";
                                                e.currentTarget.style.boxShadow = "";
                                            }}
                                        >
                                            <option value="">Select</option>
                                            <option value="Male">Male</option>
                                            <option value="Female">Female</option>
                                            <option value="Other">Other</option>
                                        </select>
                                    </div>
                                </div>
                            </div>
                        )}

                        {/* Doctor info hint */}
                        {selectedRole === "doctor" && (
                            <div
                                className="flex items-center gap-2.5 px-4 py-3 rounded-xl text-[12.5px]"
                                style={{
                                    background: "rgba(34,77,57,.05)",
                                    border: "1.5px solid rgba(34,77,57,.18)",
                                    color: "#224d39",
                                }}
                            >
                                <Stethoscope size={14} className="flex-shrink-0"/>
                                Clinic admins may review new doctor accounts before granting patient access.
                            </div>
                        )}

                        {/* Password row */}
                        <div className="grid grid-cols-2 gap-3">
                            {/* Password */}
                            <div>
                                <label className="block text-[12px] font-semibold text-gray-500 uppercase tracking-[0.06em] mb-1.5">
                                    Password
                                </label>
                                <div className="relative">
                                    <Lock size={15} className="absolute left-3.5 top-1/2 -translate-y-1/2 pointer-events-none" style={{ color: "#9ca3af" }}/>
                                    <input
                                        type={showPassword ? "text" : "password"}
                                        required
                                        value={password}
                                        onChange={(e) => setPassword(e.target.value)}
                                        placeholder="••••••••"
                                        className="h-11 w-full rounded-xl border-[1.5px] border-gray-200 pl-[38px] pr-10 text-[13.5px] text-gray-800 outline-none transition-all"
                                        onFocus={(e) => {
                                            e.currentTarget.style.borderColor = "#224d39";
                                            e.currentTarget.style.boxShadow = "0 0 0 3px rgba(34,77,57,.08)";
                                        }}
                                        onBlur={(e) => {
                                            e.currentTarget.style.borderColor = "";
                                            e.currentTarget.style.boxShadow = "";
                                        }}
                                    />
                                    <button
                                        type="button"
                                        onClick={() => setShowPassword((v) => !v)}
                                        className="absolute right-3 top-1/2 -translate-y-1/2 text-gray-350 hover:text-gray-500 transition-colors"
                                        style={{ color: "#9ca3af" }}
                                    >
                                        {showPassword ? <EyeOff size={15}/> : <Eye size={15}/>}
                                    </button>
                                </div>
                            </div>

                            {/* Confirm password */}
                            <div>
                                <label className="block text-[12px] font-semibold text-gray-500 uppercase tracking-[0.06em] mb-1.5">
                                    Confirm password
                                </label>
                                <div className="relative">
                                    <Lock size={15} className="absolute left-3.5 top-1/2 -translate-y-1/2 pointer-events-none" style={{ color: "#9ca3af" }}/>
                                    <input
                                        type={showConfirm ? "text" : "password"}
                                        required
                                        value={confirmPassword}
                                        onChange={(e) => setConfirmPassword(e.target.value)}
                                        placeholder="••••••••"
                                        className="h-11 w-full rounded-xl border-[1.5px] border-gray-200 pl-[38px] pr-10 text-[13.5px] text-gray-800 outline-none transition-all"
                                        onFocus={(e) => {
                                            e.currentTarget.style.borderColor = "#224d39";
                                            e.currentTarget.style.boxShadow = "0 0 0 3px rgba(34,77,57,.08)";
                                        }}
                                        onBlur={(e) => {
                                            e.currentTarget.style.borderColor = "";
                                            e.currentTarget.style.boxShadow = "";
                                        }}
                                    />
                                    <button
                                        type="button"
                                        onClick={() => setShowConfirm((v) => !v)}
                                        className="absolute right-3 top-1/2 -translate-y-1/2 transition-colors"
                                        style={{ color: "#9ca3af" }}
                                    >
                                        {showConfirm ? <EyeOff size={15}/> : <Eye size={15}/>}
                                    </button>
                                </div>
                            </div>
                        </div>

                        {/* hCaptcha */}
                        <div>
                            <label className="block text-[12px] font-semibold text-gray-500 uppercase tracking-[0.06em] mb-1.5">
                                Verification
                            </label>
                            {hcaptchaSiteKey ? (
                                <div
                                    className="rounded-xl overflow-hidden"
                                    style={{ border: "1.5px solid #e5e7eb", background: "#fff" }}
                                >
                                    <div className="px-3 py-3.5">
                                        <HCaptcha
                                            ref={captchaRef}
                                            sitekey={hcaptchaSiteKey}
                                            onVerify={(token) => { setError(""); setCaptchaToken(token); }}
                                            onExpire={() => setCaptchaToken("")}
                                            onChalExpired={() => setCaptchaToken("")}
                                            onError={() => { setCaptchaToken(""); setError("CAPTCHA verification failed. Please try again."); }}
                                        />
                                    </div>
                                </div>
                            ) : (
                                <div
                                    className="px-4 py-3 rounded-xl text-[12.5px]"
                                    style={{
                                        background: "rgba(251,191,36,.08)",
                                        border: "1.5px solid rgba(251,191,36,.3)",
                                        color: "#78530a",
                                    }}
                                >
                                    Add <code className="font-mono text-[11.5px] bg-amber-100 px-1.5 py-0.5 rounded">NEXT_PUBLIC_HCAPTCHA_SITE_KEY</code> to enable signup.
                                </div>
                            )}
                        </div>

                        {/* Error */}
                        {error && (
                            <div
                                className="px-4 py-3 rounded-xl text-[13px]"
                                style={{ background: "#fef2f2", border: "1.5px solid #fecaca", color: "#b91c1c" }}
                            >
                                {error}
                            </div>
                        )}

                        {/* Patient code success */}
                        {successCode && selectedRole === "patient" && (
                            <div
                                className="px-4 py-4 rounded-xl"
                                style={{ background: "rgba(34,77,57,.06)", border: "1.5px solid rgba(34,77,57,.25)" }}
                            >
                                <p className="flex items-center gap-2 text-[13px] font-semibold mb-2" style={{ color: "#224d39" }}>
                                    <ClipboardCheck size={15}/> Patient code generated
                                </p>
                                <p className="font-mono text-[22px] font-bold tracking-widest mb-1.5" style={{ color: "#1b2b1f" }}>
                                    {successCode}
                                </p>
                                <p className="text-[11.5px]" style={{ color: "rgba(34,77,57,.6)" }}>
                                    Share this code with your doctor so they can link your record. Keep it private — your UUID stays hidden.
                                </p>
                            </div>
                        )}

                        {/* Doctor sign-in hint */}
                        {!successCode && selectedRole === "doctor" && !error && (
                            <div
                                className="flex items-center gap-2.5 px-4 py-3 rounded-xl text-[12.5px]"
                                style={{ background: "#eff6ff", border: "1.5px solid #bfdbfe", color: "#1d4ed8" }}
                            >
                                <User2 size={14} className="flex-shrink-0"/>
                                Doctor accounts can sign in immediately after registering.
                            </div>
                        )}

                        {/* Submit */}
                        <button
                            type="submit"
                            disabled={loading || !hcaptchaSiteKey || !captchaToken}
                            className="w-full h-12 flex items-center justify-center gap-2 rounded-xl text-[14px] font-semibold text-white transition-all"
                            style={{
                                background: "#224d39",
                                boxShadow: "0 4px 12px rgba(34,77,57,.25)",
                                opacity: loading || !hcaptchaSiteKey || !captchaToken ? 0.65 : 1,
                                cursor: loading || !hcaptchaSiteKey || !captchaToken ? "not-allowed" : "pointer",
                            }}
                            onMouseEnter={(e) => {
                                if (!loading && captchaToken) {
                                    (e.currentTarget as HTMLButtonElement).style.transform = "translateY(-1px)";
                                    (e.currentTarget as HTMLButtonElement).style.boxShadow = "0 6px 18px rgba(34,77,57,.32)";
                                }
                            }}
                            onMouseLeave={(e) => {
                                (e.currentTarget as HTMLButtonElement).style.transform = "";
                                (e.currentTarget as HTMLButtonElement).style.boxShadow = "0 4px 12px rgba(34,77,57,.25)";
                            }}
                        >
                            {loading
                                ? "Creating your account…"
                                : !captchaToken
                                  ? "Complete verification to continue"
                                  : `Create ${selectedRole} account`}
                            <Sparkles size={15}/>
                        </button>
                    </form>

                    <p className="mt-6 text-center text-[13px] text-gray-400">
                        Already registered?{" "}
                        <Link href="/login" className="font-semibold" style={{ color: "#224d39" }}>
                            Sign in
                        </Link>
                    </p>
                </div>
            </div>
        </div>
    );
}
