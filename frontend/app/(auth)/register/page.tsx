"use client";

import { useEffect, useRef, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import HCaptcha from "@hcaptcha/react-hcaptcha";
import {
    Activity, ClipboardCheck, Eye, EyeOff, Lock, Mail, Phone, ShieldCheck, Sparkles,
    Stethoscope, User, User2, Calendar, ChevronDown,
} from "lucide-react";
import { useAuth } from "@/contexts/AuthContext";
import { generatePatientCode } from "@/lib/utils";
import { RasaCareLogo } from "@/components/shared/RasaCareLogo";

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

// Field wrapper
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

// Step cards used in left panel
const stepsData = {
    doctor: {
        label: "How it works — Doctor",
        steps: [
            { no: "01", title: "Create your doctor account", desc: "Register with your own details. There is no admin approval step." },
            { no: "02", title: "Link patient records", desc: "Enter a patient's RC code to connect their health profile to your portal." },
            { no: "03", title: "Prescribe & monitor", desc: "Generate dosha-aligned diet plans, prescribe, and review patients' adherence logs." },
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
    const [googleLoading,   setGoogleLoading]   = useState(false);

    const router = useRouter();
    const { user, register, signInWithGoogle, role: authRole } = useAuth();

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

    const handleGoogleRegister = async () => {
        setError("");
        setGoogleLoading(true);
        try {
            const { error } = await signInWithGoogle(selectedRole);
            if (error) throw error;
        } catch (err: any) {
            setError(err.message || "Failed to start Google sign-up");
            setGoogleLoading(false);
        }
    };

    if (!mounted) return null;

    const { label: stepsLabel, steps } = stepsData[selectedRole];

    return (
        <div className="min-h-screen bg-[#dce8e0] flex items-center justify-center p-4 sm:p-6 font-sans">
            <div
                className="w-full max-w-[980px] rounded-[20px] overflow-hidden grid lg:grid-cols-[1.05fr,0.95fr]"
                style={{ boxShadow: "0 32px 80px rgba(14,45,30,.28), 0 8px 24px rgba(14,45,30,.14)" }}
            >

            {/* Left panel */}
            <div
                className="bg-[#0b2c1e] p-9 sm:p-10 flex flex-col relative overflow-hidden min-h-[480px]"
            >
                {/* Glow orbs */}
                <div aria-hidden="true" className="pointer-events-none absolute inset-0">
                    <div
                        className="absolute -top-20 -right-20 w-[280px] h-[280px] rounded-full"
                        style={{ background: "radial-gradient(circle, rgba(251,191,36,.16) 0%, transparent 60%)" }}
                    />
                    <div
                        className="absolute -bottom-16 -left-10 w-[200px] h-[200px] rounded-full"
                        style={{ background: "radial-gradient(circle, rgba(45,140,82,.2) 0%, transparent 60%)" }}
                    />
                </div>

                {/* Brand */}
                <div className="relative z-10">
                    <div className="flex items-center gap-3 mb-10">
                        <RasaCareLogo size="md" onDark={true} showTagline={false} />
                    </div>

                    <div className="inline-flex items-center gap-1.5 rounded-full px-3 py-1 mb-3 text-[10px] font-bold uppercase tracking-[0.12em] text-amber-200 border border-amber-300/25 bg-amber-300/10">
                        <Activity size={10} />
                        Secure Ayurvedic Access
                    </div>
                    <h1 className="font-serif font-bold text-[28px] sm:text-[30px] leading-[1.12] text-[#fff8ef] mb-2.5">
                        Create your<br/>
                        <span className="text-amber-400">account.</span>
                    </h1>
                    <p className="text-[13px] text-[#d8f0e0]/62 leading-relaxed max-w-[280px] mb-7">
                        Join RasaCare — the Ayurvedic clinical intelligence platform for practitioners and patients.
                    </p>

                    {/* Step cards */}
                    <p className="text-[10px] font-bold uppercase tracking-[0.1em] text-white/32 mb-3">
                        {stepsLabel}
                    </p>
                    <div className="flex flex-col gap-2 flex-1 animate-fade-up">
                        {steps.map((step) => (
                            <div
                                key={step.no}
                                className="flex gap-3.5 items-start p-3.5 rounded-xl border transition-colors hover:bg-white/[0.07]"
                                style={{
                                    background: "rgba(255,255,255,0.045)",
                                    borderColor: "rgba(255,255,255,0.08)",
                                }}
                            >
                                <div
                                    className="w-[26px] h-[26px] flex-shrink-0 rounded-[7px] flex items-center justify-center font-mono text-[11px] font-bold text-amber-400"
                                    style={{
                                        background: "rgba(251,191,36,0.15)",
                                        border: "1px solid rgba(251,191,36,0.3)",
                                    }}
                                >
                                    {step.no}
                                </div>
                                <div>
                                    <p className="text-[12px] font-semibold text-white mb-0.5">
                                        {step.title}
                                    </p>
                                    <p className="text-[11px] text-white/42 leading-[1.45]">
                                        {step.desc}
                                    </p>
                                </div>
                            </div>
                        ))}
                    </div>
                </div>

                {/* Footer */}
                <div
                    className="mt-6 pt-5 flex items-center gap-2 text-[11px] text-white/28 relative z-10"
                    style={{ borderTop: "1px solid rgba(255,255,255,0.07)" }}
                >
                    <div
                        className="w-7 h-7 rounded-lg flex items-center justify-center flex-shrink-0"
                        style={{ background: "rgba(251,191,36,.12)", border: "1px solid rgba(251,191,36,.25)" }}
                    >
                        <ShieldCheck size={13} />
                    </div>
                    <p className="text-[11px]" style={{ color: "rgba(245,242,236,.3)" }}>
                        Encrypted in transit (TLS) · HIPAA-aligned
                    </p>
                </div>
            </div>

            {/* Right panel */}
            <div className="bg-white p-8 sm:p-9 flex flex-col">

                    <h2 className="font-serif font-bold text-[22px] text-gray-900 mb-1">
                        Welcome to RasaCare
                    </h2>
                    <p className="text-[13px] text-gray-500 mb-5 leading-relaxed">
                        Select your portal and fill in your details below.
                    </p>

                    {/* Role toggle */}
                    <div className="grid grid-cols-2 gap-2 mb-5">
                        {roleOptions.map((option) => {
                            const active = selectedRole === option.key;
                            const Icon = option.key === "doctor" ? Stethoscope : User2;
                            return (
                                <button
                                    key={option.key}
                                    type="button"
                                    onClick={() => setSelectedRole(option.key)}
                                    className="relative flex items-start gap-2.5 p-3 rounded-xl text-left transition-all"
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
                                        <p className="text-[13px] font-semibold" style={{ color: active ? "#1b2b1f" : "#374151" }}>
                                            {option.label}
                                        </p>
                                        <p className="text-[11px] text-gray-400 mt-0.5 leading-snug">
                                            {option.description}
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

                    {/* Google sign-up */}
                    <button
                        type="button"
                        onClick={handleGoogleRegister}
                        disabled={googleLoading}
                        className="h-11 bg-white border-[1.5px] border-gray-200 rounded-xl font-medium text-[13px] text-gray-700 flex items-center justify-center gap-2.5 transition-all hover:border-gray-300 hover:bg-gray-50 hover:shadow-[0_1px_6px_rgba(0,0,0,.06)] disabled:opacity-70 disabled:cursor-not-allowed mb-3.5"
                    >
                        <GoogleIcon />
                        {googleLoading ? "Redirecting…" : "Sign up with Google"}
                    </button>

                    {/* Divider */}
                    <div className="flex items-center gap-2.5 mb-4">
                        <div className="h-px flex-1 bg-gray-100" />
                        <span className="text-[11px] text-gray-300 font-medium">or continue with email</span>
                        <div className="h-px flex-1 bg-gray-100" />
                    </div>

                    {/* Registration form */}
                    <form onSubmit={handleRegister} className="flex flex-col gap-3.5">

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
                        <div className={selectedRole === "patient" ? "grid sm:grid-cols-2 gap-3" : ""}>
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
                            <div className="grid sm:grid-cols-2 gap-3">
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
                                Doctor accounts are self-registered. There is no admin approval step.
                            </div>
                        )}

                        {/* Password row */}
                        <div className="grid sm:grid-cols-2 gap-3">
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
                                Sign in once registration completes (confirm your email first if this deployment requires it).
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
