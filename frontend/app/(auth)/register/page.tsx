"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { ArrowRight } from "lucide-react";
import { useAuth } from "@/contexts/AuthContext";
import { RasaCareLogo } from "@/components/shared/RasaCareLogo";

function GoogleIcon() {
    return (
        <svg viewBox="0 0 24 24" className="h-4 w-4 flex-shrink-0">
            <path d="M22.56 12.25c0-.78-.07-1.53-.2-2.25H12v4.26h5.92c-.26 1.37-1.04 2.53-2.21 3.31v2.77h3.57c2.08-1.92 3.28-4.74 3.28-8.09z" fill="#4285F4"/>
            <path d="M12 23c2.97 0 5.46-.98 7.28-2.66l-3.57-2.77c-.98.66-2.23 1.06-3.71 1.06-2.86 0-5.29-1.93-6.16-4.53H2.18v2.84C3.99 20.53 7.7 23 12 23z" fill="#34A853"/>
            <path d="M5.84 14.09c-.22-.66-.35-1.36-.35-2.09s.13-1.43.35-2.09V7.07H2.18C1.43 8.55 1 10.22 1 12s.43 3.45 1.18 4.93l3.66-2.84z" fill="#FBBC05"/>
            <path d="M12 5.38c1.62 0 3.06.56 4.21 1.64l3.15-3.15C17.45 2.09 14.97 1 12 1 7.7 1 3.99 3.47 2.18 7.07l3.66 2.84c.87-2.6 3.3-4.53 6.16-4.53z" fill="#EA4335"/>
        </svg>
    );
}

function GitHubIcon() {
    return (
        <svg viewBox="0 0 24 24" className="h-4 w-4 flex-shrink-0" fill="currentColor">
            <path d="M12 0c-6.626 0-12 5.373-12 12 0 5.302 3.438 9.8 8.207 11.387.599.111.793-.261.793-.577v-2.234c-3.338.726-4.033-1.416-4.033-1.416-.546-1.387-1.333-1.756-1.333-1.756-1.089-.745.083-.729.083-.729 1.205.084 1.839 1.237 1.839 1.237 1.07 1.834 2.807 1.304 3.492.997.107-.775.418-1.305.762-1.604-2.665-.305-5.467-1.334-5.467-5.931 0-1.311.469-2.381 1.236-3.221-.124-.303-.535-1.524.117-3.176 0 0 1.008-.322 3.301 1.23.957-.266 1.983-.399 3.003-.404 1.02.005 2.047.138 3.006.404 2.291-1.552 3.297-1.23 3.297-1.23.653 1.653.242 2.874.118 3.176.77.84 1.235 1.911 1.235 3.221 0 4.609-2.807 5.624-5.479 5.921.43.372.823 1.102.823 2.222v 3.293c0 .319.192.694.801.576 4.765-1.589 8.199-6.086 8.199-11.386 0-6.627-5.373-12-12-12z"/>
        </svg>
    );
}

const roleOptions = [
    { key: "doctor" as const, label: "Doctor", desc: "Generate prescriptions" },
    { key: "patient" as const, label: "Patient", desc: "View prescribed plans" },
];

const stepsData = {
    doctor: [
        { label: "Register", desc: "Sign in with Google" },
        { label: "Complete Profile", desc: "Add clinic details" },
        { label: "Start Prescribing", desc: "Link patients & generate" },
    ],
    patient: [
        { label: "Register", desc: "Sign in with Google" },
        { label: "Complete Profile", desc: "Enter health details" },
        { label: "Get RC Code", desc: "Share with your doctor" },
    ],
};

export default function RegisterPage() {
    const [selectedRole, setSelectedRole] = useState<"patient" | "doctor">("patient");
    const [error, setError] = useState("");
    const [googleLoading, setGoogleLoading] = useState(false);
    const [gitHubLoading, setGitHubLoading] = useState(false);

    const router = useRouter();
    const { user, signInWithGoogle, signInWithGitHub, role } = useAuth();

    useEffect(() => {
        if (user && role) {
            router.push(role === "doctor" ? "/doctor/dashboard" : "/patient/dashboard");
        }
    }, [user, role, router]);

    const handleGoogleRegister = async () => {
        setError("");
        setGoogleLoading(true);
        try {
            console.log("Starting Google sign-up with role:", selectedRole);
            const { error } = await signInWithGoogle(selectedRole);
            if (error) {
                console.error("Google sign-up error:", error);
                throw error;
            }
        } catch (err: any) {
            const errMsg = err.message || "Failed to start Google sign-up";
            console.error("Google register handler error:", errMsg, err);
            setError(errMsg);
            setGoogleLoading(false);
        }
    };

    const handleGitHubRegister = async () => {
        setError("");
        setGitHubLoading(true);
        try {
            console.log("Starting GitHub sign-up with role:", selectedRole);
            const { error } = await signInWithGitHub(selectedRole);
            if (error) {
                console.error("GitHub sign-up error:", error);
                throw error;
            }
        } catch (err: any) {
            const errMsg = err.message || "Failed to start GitHub sign-up";
            console.error("GitHub register handler error:", errMsg, err);
            setError(errMsg);
            setGitHubLoading(false);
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
                    {/* Steps Indicator */}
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
                                    <p className="text-xs mt-1" style={{ color: "#4B5563" }}>
                                        {step.desc}
                                    </p>

                                    {idx < steps.length - 1 && (
                                        <div
                                            className="h-0.5 absolute w-1/4 -right-1/4 top-5"
                                            style={{ background: "#E5E7EB" }}
                                        />
                                    )}
                                </div>
                            ))}
                        </div>
                    </div>

                    {/* Content */}
                    <div className="mb-8">
                        <h1
                            className="text-4xl font-bold mb-2 tracking-tight"
                            style={{ fontFamily: "'Courier Prime', monospace", color: "#000000" }}
                        >
                            Create Account
                        </h1>
                        <p style={{ color: "#4B5563", fontSize: "15px" }}>
                            Register as {selectedRole === "doctor" ? "a doctor" : "a patient"} and get started.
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

                    {error && (
                        <div className="p-3 border text-sm rounded mb-6" style={{ borderColor: "#FCA5A5", background: "#FEF2F2", color: "#DC2626" }}>
                            {error}
                        </div>
                    )}

                    {/* Google Sign-Up */}
                    <button
                        type="button"
                        onClick={handleGoogleRegister}
                        disabled={googleLoading}
                        className="w-full h-11 border font-medium flex items-center justify-center gap-2 rounded transition-colors mb-3"
                        style={{
                            borderColor: "#1B7D3A",
                            background: googleLoading ? "#F9FAFB" : "#1B7D3A",
                            color: googleLoading ? "#000000" : "#FFFFFF",
                            cursor: googleLoading ? "not-allowed" : "pointer",
                        }}
                    >
                        <GoogleIcon />
                        {googleLoading ? "Signing up..." : "Sign up with Google"}
                    </button>

                    {/* GitHub Sign-Up */}
                    <button
                        type="button"
                        onClick={handleGitHubRegister}
                        disabled={gitHubLoading}
                        className="w-full h-11 border border-gray-300 font-medium flex items-center justify-center gap-2 rounded transition-colors hover:bg-gray-50 mb-8"
                        style={{
                            background: gitHubLoading ? "#F9FAFB" : "#FFFFFF",
                            color: "#1F2937",
                            cursor: gitHubLoading ? "not-allowed" : "pointer",
                        }}
                    >
                        <GitHubIcon />
                        {gitHubLoading ? "Signing up..." : "Sign up with GitHub"}
                    </button>

                    {/* Footer */}
                    <p className="text-center text-sm" style={{ color: "#4B5563" }}>
                        Already have an account?{" "}
                        <Link href="/login" className="font-semibold transition-colors hover:text-green-700" style={{ color: "#1B7D3A" }}>
                            Sign in
                        </Link>
                    </p>
                </div>
            </div>
        </div>
    );
}
