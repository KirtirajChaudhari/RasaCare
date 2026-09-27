"use client";

import { useEffect, useRef, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import HCaptcha from "@hcaptcha/react-hcaptcha";
import { Eye, EyeOff, Lock, Mail, Phone, User, Calendar, ChevronDown, ArrowRight } from "lucide-react";
import { useAuth } from "@/contexts/AuthContext";
import { generatePatientCode } from "@/lib/utils";
import { RasaCareLogo } from "@/components/shared/RasaCareLogo";

function GoogleIcon() {
    return (
        <svg viewBox="0 0 24 24" className="h-4 w-4">
            <path d="M22.56 12.25c0-.78-.07-1.53-.2-2.25H12v4.26h5.92c-.26 1.37-1.04 2.53-2.21 3.31v2.77h3.57c2.08-1.92 3.28-4.74 3.28-8.09z" fill="#4285F4"/>
            <path d="M12 23c2.97 0 5.46-.98 7.28-2.66l-3.57-2.77c-.98.66-2.23 1.06-3.71 1.06-2.86 0-5.29-1.93-6.16-4.53H2.18v2.84C3.99 20.53 7.7 23 12 23z" fill="#34A853"/>
            <path d="M5.84 14.09c-.22-.66-.35-1.36-.35-2.09s.13-1.43.35-2.09V7.07H2.18C1.43 8.55 1 10.22 1 12s.43 3.45 1.18 4.93l3.66-2.84z" fill="#FBBC05"/>
            <path d="M12 5.38c1.62 0 3.06.56 4.21 1.64l3.15-3.15C17.45 2.09 14.97 1 12 1 7.7 1 3.99 3.47 2.18 7.07l3.66 2.84c.87-2.6 3.3-4.53 6.16-4.53z" fill="#EA4335"/>
        </svg>
    );
}

const roleOptions = [
    { key: "doctor" as const, label: "Doctor", desc: "Generate prescriptions" },
    { key: "patient" as const, label: "Patient", desc: "View prescribed plans" },
];

const stepsData = {
    doctor: [
        { label: "Account", desc: "Register credentials" },
        { label: "Patients", desc: "Link patient records" },
        { label: "Prescribe", desc: "Generate & manage" },
    ],
    patient: [
        { label: "Account", desc: "Get patient code" },
        { label: "Share", desc: "Give to your doctor" },
        { label: "Follow", desc: "Track your diet" },
    ],
};

export default function RegisterPage() {
    const hcaptchaSiteKey = process.env.NEXT_PUBLIC_HCAPTCHA_SITE_KEY;
    const captchaRef = useRef<HCaptcha>(null);

    const [name, setName] = useState("");
    const [email, setEmail] = useState("");
    const [phone, setPhone] = useState("");
    const [dob, setDob] = useState("");
    const [gender, setGender] = useState("");
    const [password, setPassword] = useState("");
    const [confirmPassword, setConfirmPassword] = useState("");
    const [showPassword, setShowPassword] = useState(false);
    const [showConfirm, setShowConfirm] = useState(false);
    const [error, setError] = useState("");
    const [loading, setLoading] = useState(false);
    const [successCode, setSuccessCode] = useState<string | null>(null);
    const [selectedRole, setSelectedRole] = useState<"patient" | "doctor">("patient");
    const [captchaToken, setCaptchaToken] = useState("");
    const [googleLoading, setGoogleLoading] = useState(false);

    const router = useRouter();
    const { user, register, signInWithGoogle, role: authRole } = useAuth();

    useEffect(() => {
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
            setError("Phone number required");
            return;
        }
        if (selectedRole === "patient" && (!dob || !gender)) {
            setError("DOB and gender required");
            return;
        }
        if (!hcaptchaSiteKey) {
            setError("CAPTCHA not configured");
            return;
        }
        if (!captchaToken) {
            setError("Complete verification");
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

            const { error, data } = await register(email, password, name, metadata, captchaToken);
            if (error) throw error;

            if (patientCode) {
                setSuccessCode(patientCode);
                // Log for debugging
                console.log("Registration success. Patient code:", patientCode, "Session:", data?.session ? "exists" : "none");
            }
            setName("");
            setEmail("");
            setPhone("");
            setDob("");
            setGender("");
            setPassword("");
            setConfirmPassword("");
        } catch (err: unknown) {
            const errMsg = (err as Error).message || "Failed to register";
            console.error("Registration error:", errMsg, err);
            setError(errMsg);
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

    const steps = stepsData[selectedRole];

    return (
        <div className="bg-white min-h-screen flex flex-col" style={{ background: "#FFFFFF" }}>
            {/* Header */}
            <div className="px-6 py-6 border-b sm:px-10 lg:px-16" style={{ borderColor: "#E5E7EB" }}>
                <Link href="/" className="flex items-center gap-2">
                    <RasaCareLogo size="md" onDark={false} showTagline={false} />
                </Link>
            </div>

            {/* Main */}
            <div className="flex-1 flex items-center justify-center px-6 py-12 sm:px-10 lg:px-16">
                <div className="w-full max-w-2xl">
                    {/* Steps Indicator - Horizontal */}
                    <div className="mb-12">
                        <div className="flex items-end justify-between">
                            {steps.map((step, idx) => (
                                <div key={idx} className="flex-1 text-center">
                                    <div
                                        className="w-10 h-10 flex items-center justify-center font-bold text-sm mx-auto mb-2 rounded-full"
                                        style={{ background: "#1B7D3A", color: "#FFFFFF" }}
                                    >
                                        {idx + 1}
                                    </div>
                                    <p className="text-xs font-bold" style={{ color: "#1B7D3A" }}>
                                        {step.label}
                                    </p>
                                    <p className="text-xs mt-1" style={{ color: "#666666" }}>
                                        {step.desc}
                                    </p>

                                    {idx < steps.length - 1 && (
                                        <div
                                            className="h-0.5 absolute w-1/4 -right-1/4 top-5"
                                            style={{ background: "#CCCCCC" }}
                                        />
                                    )}
                                </div>
                            ))}
                        </div>
                    </div>

                    {/* Form */}
                    <div className="mb-8">
                        <h1 className="text-4xl font-bold mb-2 tracking-tight" style={{ fontFamily: "'Courier Prime', monospace", color: "#000000" }}>
                            Create account
                        </h1>
                        <p style={{ color: "#4B5563", fontSize: "15px", lineHeight: "1.6" }}>
                            Register for RasaCare.
                        </p>
                    </div>

                    {/* Role Selection */}
                    <div className="grid grid-cols-2 gap-3 mb-8">
                        {roleOptions.map((opt) => (
                            <button
                                key={opt.key}
                                type="button"
                                onClick={() => setSelectedRole(opt.key)}
                                className="p-3 border rounded transition-all"
                                style={{
                                    borderColor: selectedRole === opt.key ? "#1B7D3A" : "#E5E7EB",
                                    background: selectedRole === opt.key ? "#F0FDF4" : "#FFFFFF",
                                    color: selectedRole === opt.key ? "#1B7D3A" : "#000000",
                                }}
                            >
                                <div className="font-semibold text-sm">{opt.label}</div>
                                <div className="text-xs mt-1" style={{ color: "#4B5563" }}>{opt.desc}</div>
                            </button>
                        ))}
                    </div>

                    {/* Google */}
                    <button
                        type="button"
                        onClick={handleGoogleRegister}
                        disabled={googleLoading}
                        className="w-full h-11 border font-medium flex items-center justify-center gap-2 rounded mb-4 transition-colors"
                        style={{
                            borderColor: "#E5E7EB",
                            background: googleLoading ? "#F9FAFB" : "#FFFFFF",
                            color: "#000000",
                            cursor: googleLoading ? "not-allowed" : "pointer",
                        }}
                    >
                        <GoogleIcon />
                        {googleLoading ? "Redirecting..." : "Sign up with Google"}
                    </button>

                    {/* Divider */}
                    <div className="flex items-center gap-3 mb-6">
                        <div className="flex-1" style={{ borderTop: `1px solid #E5E7EB` }} />
                        <span className="text-xs" style={{ color: "#9CA3AF" }}>or</span>
                        <div className="flex-1" style={{ borderTop: `1px solid #E5E7EB` }} />
                    </div>

                    {/* Form */}
                    <form className="space-y-4" onSubmit={handleRegister}>
                        <div>
                            <label className="block text-sm font-semibold mb-2" style={{ color: "#000000" }}>Name</label>
                            <div className="relative">
                                <User className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4" style={{ color: "#9CA3AF" }} />
                                <input
                                    type="text"
                                    required
                                    className="w-full h-11 pl-10 pr-3 border rounded transition-colors focus:outline-none focus:ring-2 focus:ring-offset-0"
                                    style={{ borderColor: "#E5E7EB", color: "#000000" }}
                                    onFocus={(e) => e.target.style.borderColor = "#1B7D3A"}
                                    onBlur={(e) => e.target.style.borderColor = "#E5E7EB"}
                                    placeholder="Aria Patel"
                                    value={name}
                                    onChange={(e) => setName(e.target.value)}
                                />
                            </div>
                        </div>

                        <div>
                            <label className="block text-sm font-semibold mb-2" style={{ color: "#000000" }}>Email</label>
                            <div className="relative">
                                <Mail className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4" style={{ color: "#9CA3AF" }} />
                                <input
                                    type="email"
                                    required
                                    className="w-full h-11 pl-10 pr-3 border rounded transition-colors focus:outline-none focus:ring-2 focus:ring-offset-0"
                                    style={{ borderColor: "#E5E7EB", color: "#000000" }}
                                    onFocus={(e) => e.target.style.borderColor = "#1B7D3A"}
                                    onBlur={(e) => e.target.style.borderColor = "#E5E7EB"}
                                    placeholder="you@example.com"
                                    value={email}
                                    onChange={(e) => setEmail(e.target.value)}
                                />
                            </div>
                        </div>

                        {selectedRole === "patient" && (
                            <>
                                <div>
                                    <label className="block text-sm font-bold mb-2">Phone</label>
                                    <div className="relative">
                                        <Phone className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4" style={{ color: "#999999" }} />
                                        <input
                                            type="tel"
                                            required
                                            className="w-full h-11 pl-10 pr-3 border rounded"
                                            style={{ borderColor: "#CCCCCC" }}
                                            placeholder="+1 234 567 8900"
                                            value={phone}
                                            onChange={(e) => setPhone(e.target.value)}
                                        />
                                    </div>
                                </div>

                                <div className="grid grid-cols-2 gap-3">
                                    <div>
                                        <label className="block text-sm font-bold mb-2">DOB</label>
                                        <div className="relative">
                                            <Calendar className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4" style={{ color: "#999999" }} />
                                            <input
                                                type="date"
                                                required
                                                className="w-full h-11 pl-10 pr-3 border rounded"
                                                style={{ borderColor: "#CCCCCC" }}
                                                value={dob}
                                                onChange={(e) => setDob(e.target.value)}
                                            />
                                        </div>
                                    </div>

                                    <div>
                                        <label className="block text-sm font-bold mb-2">Gender</label>
                                        <div className="relative">
                                            <ChevronDown className="absolute right-3 top-1/2 -translate-y-1/2 w-4 h-4 pointer-events-none" style={{ color: "#999999" }} />
                                            <select
                                                required
                                                className="w-full h-11 pl-3 pr-10 border rounded appearance-none"
                                                style={{ borderColor: "#CCCCCC" }}
                                                value={gender}
                                                onChange={(e) => setGender(e.target.value)}
                                            >
                                                <option value="">Select</option>
                                                <option value="Male">Male</option>
                                                <option value="Female">Female</option>
                                                <option value="Other">Other</option>
                                            </select>
                                        </div>
                                    </div>
                                </div>
                            </>
                        )}

                        <div className="grid grid-cols-2 gap-3">
                            <div>
                                <label className="block text-sm font-bold mb-2">Password</label>
                                <div className="relative">
                                    <Lock className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4" style={{ color: "#999999" }} />
                                    <input
                                        type={showPassword ? "text" : "password"}
                                        required
                                        className="w-full h-11 pl-10 pr-10 border rounded"
                                        style={{ borderColor: "#CCCCCC" }}
                                        placeholder="••••••••"
                                        value={password}
                                        onChange={(e) => setPassword(e.target.value)}
                                    />
                                    <button
                                        type="button"
                                        onClick={() => setShowPassword(!showPassword)}
                                        className="absolute right-3 top-1/2 -translate-y-1/2"
                                        tabIndex={-1}
                                    >
                                        {showPassword ? <EyeOff size={16} /> : <Eye size={16} />}
                                    </button>
                                </div>
                            </div>

                            <div>
                                <label className="block text-sm font-bold mb-2">Confirm</label>
                                <div className="relative">
                                    <Lock className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4" style={{ color: "#999999" }} />
                                    <input
                                        type={showConfirm ? "text" : "password"}
                                        required
                                        className="w-full h-11 pl-10 pr-10 border rounded"
                                        style={{ borderColor: "#CCCCCC" }}
                                        placeholder="••••••••"
                                        value={confirmPassword}
                                        onChange={(e) => setConfirmPassword(e.target.value)}
                                    />
                                    <button
                                        type="button"
                                        onClick={() => setShowConfirm(!showConfirm)}
                                        className="absolute right-3 top-1/2 -translate-y-1/2"
                                        tabIndex={-1}
                                    >
                                        {showConfirm ? <EyeOff size={16} /> : <Eye size={16} />}
                                    </button>
                                </div>
                            </div>
                        </div>

                        {/* CAPTCHA */}
                        <div>
                            <label className="block text-sm font-bold mb-2">Verification</label>
                            {hcaptchaSiteKey ? (
                                <div className="rounded border p-3" style={{ borderColor: "#CCCCCC" }}>
                                    <HCaptcha
                                        ref={captchaRef}
                                        sitekey={hcaptchaSiteKey}
                                        onVerify={(token) => { setError(""); setCaptchaToken(token); }}
                                        onExpire={() => setCaptchaToken("")}
                                        onChalExpired={() => setCaptchaToken("")}
                                        onError={() => { setCaptchaToken(""); setError("CAPTCHA failed"); }}
                                    />
                                </div>
                            ) : (
                                <div className="p-3 border text-sm rounded" style={{ borderColor: "#CCCCCC", background: "#F5F5F5", color: "#666666" }}>
                                    Add NEXT_PUBLIC_HCAPTCHA_SITE_KEY env var
                                </div>
                            )}
                        </div>

                        {error && (
                            <div className="p-3 border text-sm rounded" style={{ borderColor: "#DC2626", background: "#FEF2F2", color: "#DC2626" }}>
                                {error}
                            </div>
                        )}

                        {successCode && selectedRole === "patient" && (
                            <div className="p-4 border rounded" style={{ borderColor: "#1B7D3A", background: "#F0FDF4", color: "#1B7D3A" }}>
                                <p className="font-bold mb-2">Patient code: {successCode}</p>
                                <p className="text-sm" style={{ color: "#333333" }}>
                                    Share with your doctor for account linking.
                                </p>
                            </div>
                        )}

                        <button
                            type="submit"
                            disabled={loading || !hcaptchaSiteKey || !captchaToken}
                            className="w-full h-11 font-bold border rounded flex items-center justify-center gap-2 transition-colors mt-6"
                            style={{
                                background: loading || !captchaToken ? "#CCCCCC" : "#1B7D3A",
                                color: "#FFFFFF",
                                borderColor: "#1B7D3A",
                                cursor: loading || !captchaToken ? "not-allowed" : "pointer",
                            }}
                        >
                            {loading ? "Creating..." : "Create account"}
                            {!loading && <ArrowRight size={16} />}
                        </button>
                    </form>

                    <p className="text-center text-sm mt-8" style={{ color: "#666666" }}>
                        Already have account?{" "}
                        <Link href="/login" className="font-bold" style={{ color: "#1B7D3A" }}>
                            Sign in
                        </Link>
                    </p>
                </div>
            </div>
        </div>
    );
}
