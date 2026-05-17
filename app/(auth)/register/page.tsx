"use client";

import { useEffect, useRef, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import HCaptcha from "@hcaptcha/react-hcaptcha";
import { ClipboardCheck, Shield, Sparkles, Stethoscope, User2 } from "lucide-react";
import { useAuth } from "@/contexts/AuthContext";
import { generatePatientCode } from "@/lib/utils";

const roleOptions: Array<{ key: "doctor" | "patient"; label: string; description: string }> = [
    {
        key: "patient",
        label: "Patient Portal",
        description: "Track prescriptions, adherence, and daily plans.",
    },
    {
        key: "doctor",
        label: "Doctor Portal",
        description: "Manage patients, link RC codes, and prescribe diets.",
    },
];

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
    const [error, setError] = useState("");
    const [loading, setLoading] = useState(false);
    const [successCode, setSuccessCode] = useState<string | null>(null);
    const [selectedRole, setSelectedRole] = useState<"patient" | "doctor">("patient");
    const [captchaToken, setCaptchaToken] = useState("");
    const [mounted, setMounted] = useState(false);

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

        console.log("DEBUG: Attempting registration with captchaToken:", captchaToken ? "present" : "missing");

        const patientCode = selectedRole === "patient" ? generatePatientCode() : null;
        setLoading(true);

        try {
            const metadata: Record<string, any> = { role: selectedRole };
            if (phone) {
                metadata.phone = phone;
            }
            if (patientCode) {
                metadata.patient_code = patientCode;
                metadata.dob = dob;
                metadata.gender = gender;
            }

            const { error } = await register(email, password, name, metadata, captchaToken);
            if (error) throw error;

            if (patientCode) {
                setSuccessCode(patientCode);
            }

            setName("");
            setEmail("");
            setPhone("");
            setDob("");
            setGender("");
            setPassword("");
            setConfirmPassword("");
        } catch (err: any) {
            setError(err.message || "Failed to register");
            setSuccessCode(null);
        } finally {
            setCaptchaToken("");
            captchaRef.current?.resetCaptcha();
            setLoading(false);
        }
    };

    if (!mounted) {
        return null;
    }

    return (
        <div className="min-h-screen bg-[#f4efe4] py-12">
            <div className="mx-auto flex max-w-5xl flex-col gap-10 rounded-3xl bg-white/90 p-8 shadow-2xl lg:flex-row">
                <div className="flex-1 space-y-6 border-r border-dashed border-amber-200 pr-0 lg:pr-8">
                    <div className="flex items-center gap-3 text-amber-600">
                        <Shield size={28} />
                        <p className="text-sm uppercase tracking-[0.4em]">Secure Onboarding</p>
                    </div>
                    <h1 className="text-3xl font-semibold text-[#1b2b1f]">
                        Create your Ayurvedic profile and receive the right portal access.
                    </h1>
                    <div className="space-y-4 rounded-2xl bg-amber-50 p-6">
                        <div className="flex items-start gap-3">
                            <span className="mt-1 inline-flex h-8 w-8 items-center justify-center rounded-full bg-amber-200 text-sm font-semibold text-amber-900">
                                1
                            </span>
                            <p className="text-sm text-amber-900">
                                Tell us who you are (doctor or patient). We tailor metadata accordingly.
                            </p>
                        </div>
                        <div className="flex items-start gap-3">
                            <span className="mt-1 inline-flex h-8 w-8 items-center justify-center rounded-full bg-amber-200 text-sm font-semibold text-amber-900">
                                2
                            </span>
                            <p className="text-sm text-amber-900">
                                Patients get a secure RC code immediately after signup to share with doctors.
                            </p>
                        </div>
                        <div className="flex items-start gap-3">
                            <span className="mt-1 inline-flex h-8 w-8 items-center justify-center rounded-full bg-amber-200 text-sm font-semibold text-amber-900">
                                3
                            </span>
                            <p className="text-sm text-amber-900">
                                Doctors link patients using RC codes and keep prescriptions in sync.
                            </p>
                        </div>
                    </div>
                </div>

                <div className="flex-1 space-y-6">
                    <div>
                        <h2 className="text-2xl font-semibold text-[#1b2b1f]">Create your RasaCare account</h2>
                        <p className="text-sm text-gray-500">Select a portal and complete the form below.</p>
                    </div>

                    <div className="grid grid-cols-2 gap-3">
                        {roleOptions.map((option) => (
                            <button
                                key={option.key}
                                type="button"
                                onClick={() => setSelectedRole(option.key)}
                                className={`rounded-2xl border px-4 py-4 text-left transition ${
                                    selectedRole === option.key ? "border-green-600 bg-green-50" : "border-gray-200 bg-white"
                                }`}
                            >
                                <p className="text-sm font-semibold text-gray-900">{option.label}</p>
                                <p className="text-xs text-gray-500">{option.description}</p>
                            </button>
                        ))}
                    </div>

                    <form className="space-y-5" onSubmit={handleRegister}>
                        <div>
                            <label className="block text-sm font-medium text-gray-700">Full Name</label>
                            <input
                                type="text"
                                required
                                className="mt-1 w-full rounded-2xl border border-gray-200 px-4 py-3 text-sm shadow-sm focus:border-green-600 focus:outline-none focus:ring-2 focus:ring-green-100"
                                placeholder="Aria Patel"
                                value={name}
                                onChange={(e) => setName(e.target.value)}
                            />
                        </div>

                        <div className="grid gap-4 md:grid-cols-2">
                            <div>
                                <label className="block text-sm font-medium text-gray-700">Email address</label>
                                <input
                                    type="email"
                                    required
                                    className="mt-1 w-full rounded-2xl border border-gray-200 px-4 py-3 text-sm shadow-sm focus:border-green-600 focus:outline-none focus:ring-2 focus:ring-green-100"
                                    placeholder="you@example.com"
                                    value={email}
                                    onChange={(e) => setEmail(e.target.value)}
                                />
                            </div>
                            {selectedRole === "patient" && (
                                <div>
                                    <label className="block text-sm font-medium text-gray-700">Phone number</label>
                                    <input
                                        type="tel"
                                        required
                                        className="mt-1 w-full rounded-2xl border border-gray-200 px-4 py-3 text-sm shadow-sm focus:border-green-600 focus:outline-none focus:ring-2 focus:ring-green-100"
                                        placeholder="+91 99999 12345"
                                        value={phone}
                                        onChange={(e) => setPhone(e.target.value)}
                                    />
                                </div>
                            )}
                        </div>

                        {selectedRole === "patient" && (
                            <div className="grid gap-4 md:grid-cols-2">
                                <div>
                                    <label className="block text-sm font-medium text-gray-700">Date of Birth</label>
                                    <input
                                        type="date"
                                        required
                                        className="mt-1 w-full rounded-2xl border border-gray-200 px-4 py-3 text-sm shadow-sm focus:border-green-600 focus:outline-none focus:ring-2 focus:ring-green-100"
                                        value={dob}
                                        onChange={(e) => setDob(e.target.value)}
                                    />
                                </div>
                                <div>
                                    <label className="block text-sm font-medium text-gray-700">Gender</label>
                                    <select
                                        required
                                        className="mt-1 w-full rounded-2xl border border-gray-200 px-4 py-3 text-sm shadow-sm focus:border-green-600 focus:outline-none focus:ring-2 focus:ring-green-100"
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
                        )}

                        {selectedRole === "doctor" && (
                            <div className="rounded-2xl border border-dashed border-green-200 bg-green-50 px-4 py-3 text-xs text-green-900">
                                <p className="flex items-center gap-2">
                                    <Stethoscope size={14} />
                                    Clinic admins may review new doctor accounts before granting patient access.
                                </p>
                            </div>
                        )}

                        <div className="grid gap-4 md:grid-cols-2">
                            <div>
                                <label className="block text-sm font-medium text-gray-700">Password</label>
                                <input
                                    type="password"
                                    required
                                    className="mt-1 w-full rounded-2xl border border-gray-200 px-4 py-3 text-sm shadow-sm focus:border-green-600 focus:outline-none focus:ring-2 focus:ring-green-100"
                                    placeholder="••••••••"
                                    value={password}
                                    onChange={(e) => setPassword(e.target.value)}
                                />
                            </div>
                            <div>
                                <label className="block text-sm font-medium text-gray-700">Confirm password</label>
                                <input
                                    type="password"
                                    required
                                    className="mt-1 w-full rounded-2xl border border-gray-200 px-4 py-3 text-sm shadow-sm focus:border-green-600 focus:outline-none focus:ring-2 focus:ring-green-100"
                                    placeholder="••••••••"
                                    value={confirmPassword}
                                    onChange={(e) => setConfirmPassword(e.target.value)}
                                />
                            </div>
                        </div>

                        <div className="space-y-2">
                            <label className="block text-sm font-medium text-gray-700">Verification</label>
                            {hcaptchaSiteKey ? (
                                <div className="overflow-hidden rounded-2xl border border-gray-200 bg-white px-3 py-4 shadow-sm">
                                    <HCaptcha
                                        ref={captchaRef}
                                        sitekey={hcaptchaSiteKey}
                                        onVerify={(token) => {
                                            setError("");
                                            setCaptchaToken(token);
                                        }}
                                        onExpire={() => setCaptchaToken("")}
                                        onChalExpired={() => setCaptchaToken("")}
                                        onError={() => {
                                            setCaptchaToken("");
                                            setError("CAPTCHA verification failed. Please try again.");
                                        }}
                                    />
                                </div>
                            ) : (
                                <div className="rounded-2xl border border-amber-200 bg-amber-50 px-4 py-3 text-sm text-amber-900">
                                    Add NEXT_PUBLIC_HCAPTCHA_SITE_KEY to the frontend environment to enable signup.
                                </div>
                            )}
                        </div>

                        {error && (
                            <div className="rounded-2xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
                                {error}
                            </div>
                        )}

                        {successCode && selectedRole === "patient" && (
                            <div className="rounded-2xl border border-green-200 bg-green-50 px-4 py-4 text-sm text-green-800">
                                <p className="flex items-center gap-2 font-semibold">
                                    <ClipboardCheck size={16} /> Patient code generated
                                </p>
                                <p className="mt-2 text-2xl font-mono tracking-widest text-green-900">{successCode}</p>
                                <p className="mt-2 text-xs text-green-900/80">
                                    Share this code with your doctor so they can link your record. Keep it private—your UUID stays hidden.
                                </p>
                            </div>
                        )}

                        {!successCode && selectedRole === "doctor" && !error && (
                            <div className="rounded-2xl border border-blue-200 bg-blue-50 px-4 py-4 text-sm text-blue-900">
                                <p className="flex items-center gap-2">
                                    <User2 size={16} /> Doctor accounts can sign in immediately after registering.
                                </p>
                            </div>
                        )}

                        <button
                            type="submit"
                            disabled={loading || !hcaptchaSiteKey || !captchaToken}
                            className="flex w-full items-center justify-center gap-2 rounded-2xl bg-[#224d39] px-6 py-3 text-sm font-semibold text-white transition hover:bg-[#1b3c2c] disabled:cursor-not-allowed disabled:opacity-70"
                        >
                            {loading
                                ? "Creating secure account..."
                                : !captchaToken
                                  ? "Complete verification to continue"
                                  : `Create ${selectedRole} account`}
                            <Sparkles size={16} />
                        </button>
                    </form>

                    <p className="text-center text-sm text-gray-600">
                        Already registered?{" "}
                        <Link href="/login" className="font-semibold text-green-700">
                            Return to login
                        </Link>
                    </p>
                </div>
            </div>
        </div>
    );
}
