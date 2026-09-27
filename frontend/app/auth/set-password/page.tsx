"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { Eye, EyeOff, Lock, ArrowRight } from "lucide-react";
import { useAuth } from "@/contexts/AuthContext";
import { api } from "@/lib/api";
import { RasaCareLogo } from "@/components/shared/RasaCareLogo";

export default function SetPasswordPage() {
    const [password, setPassword] = useState("");
    const [confirmPassword, setConfirmPassword] = useState("");
    const [showPassword, setShowPassword] = useState(false);
    const [showConfirm, setShowConfirm] = useState(false);
    const [error, setError] = useState("");
    const [loading, setLoading] = useState(false);
    const router = useRouter();
    const { user, role } = useAuth();

    useEffect(() => {
        // Redirect if not logged in or already has password set
        if (!user) {
            router.push("/login");
        }
    }, [user, router]);

    const handleSetPassword = async (e: React.FormEvent) => {
        e.preventDefault();
        setError("");

        if (password !== confirmPassword) {
            setError("Passwords do not match");
            return;
        }
        if (password.length < 6) {
            setError("Password must be at least 6 characters");
            return;
        }

        setLoading(true);
        try {
            await api.setPassword(password);
            router.replace(role === "doctor" ? "/doctor/dashboard" : "/patient/dashboard");
        } catch (err: any) {
            setError(err.message || "Failed to set password");
        } finally {
            setLoading(false);
        }
    };

    return (
        <div className="bg-white min-h-screen flex flex-col" style={{ background: "#FFFFFF" }}>
            {/* Header */}
            <div className="px-6 py-6 border-b sm:px-10 lg:px-16" style={{ borderColor: "#E5E7EB" }}>
                <div className="flex items-center gap-2">
                    <RasaCareLogo size="md" onDark={false} showTagline={false} />
                </div>
            </div>

            {/* Main */}
            <div className="flex-1 flex items-center justify-center px-6 py-12 sm:px-10 lg:px-16">
                <div className="w-full max-w-md">
                    <div className="mb-8">
                        <h1
                            className="text-4xl font-bold mb-2 tracking-tight"
                            style={{ fontFamily: "'Courier Prime', monospace", color: "#000000" }}
                        >
                            Set Password
                        </h1>
                        <p style={{ color: "#4B5563", fontSize: "15px" }}>
                            Create a password to log in with email. You can always use Google to sign in.
                        </p>
                    </div>

                    <form className="space-y-4" onSubmit={handleSetPassword}>
                        <div>
                            <label className="block text-sm font-semibold mb-2" style={{ color: "#000000" }}>
                                Password
                            </label>
                            <div className="relative">
                                <Lock
                                    className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4"
                                    style={{ color: "#9CA3AF" }}
                                />
                                <input
                                    type={showPassword ? "text" : "password"}
                                    required
                                    className="w-full h-11 pl-10 pr-10 border rounded transition-colors focus:outline-none"
                                    style={{ borderColor: "#E5E7EB", background: "#FFFFFF", color: "#000000" }}
                                    onFocus={(e) => (e.target.style.borderColor = "#1B7D3A")}
                                    onBlur={(e) => (e.target.style.borderColor = "#E5E7EB")}
                                    placeholder="••••••••"
                                    value={password}
                                    onChange={(e) => setPassword(e.target.value)}
                                />
                                <button
                                    type="button"
                                    onClick={() => setShowPassword(!showPassword)}
                                    className="absolute right-3 top-1/2 -translate-y-1/2"
                                    style={{ color: "#4B5563" }}
                                    tabIndex={-1}
                                >
                                    {showPassword ? <EyeOff size={16} /> : <Eye size={16} />}
                                </button>
                            </div>
                        </div>

                        <div>
                            <label className="block text-sm font-semibold mb-2" style={{ color: "#000000" }}>
                                Confirm Password
                            </label>
                            <div className="relative">
                                <Lock
                                    className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4"
                                    style={{ color: "#9CA3AF" }}
                                />
                                <input
                                    type={showConfirm ? "text" : "password"}
                                    required
                                    className="w-full h-11 pl-10 pr-10 border rounded transition-colors focus:outline-none"
                                    style={{ borderColor: "#E5E7EB", background: "#FFFFFF", color: "#000000" }}
                                    onFocus={(e) => (e.target.style.borderColor = "#1B7D3A")}
                                    onBlur={(e) => (e.target.style.borderColor = "#E5E7EB")}
                                    placeholder="••••••••"
                                    value={confirmPassword}
                                    onChange={(e) => setConfirmPassword(e.target.value)}
                                />
                                <button
                                    type="button"
                                    onClick={() => setShowConfirm(!showConfirm)}
                                    className="absolute right-3 top-1/2 -translate-y-1/2"
                                    style={{ color: "#4B5563" }}
                                    tabIndex={-1}
                                >
                                    {showConfirm ? <EyeOff size={16} /> : <Eye size={16} />}
                                </button>
                            </div>
                        </div>

                        {error && (
                            <div className="p-3 border text-sm rounded" style={{ borderColor: "#FCA5A5", background: "#FEF2F2", color: "#DC2626" }}>
                                {error}
                            </div>
                        )}

                        <button
                            type="submit"
                            disabled={loading}
                            className="w-full h-11 font-semibold border rounded flex items-center justify-center gap-2 transition-colors mt-6"
                            style={{
                                background: loading ? "#A5A5A5" : "#1B7D3A",
                                color: "#FFFFFF",
                                borderColor: "#1B7D3A",
                                cursor: loading ? "not-allowed" : "pointer",
                            }}
                        >
                            {loading ? "Setting password..." : "Set Password"}
                            {!loading && <ArrowRight size={16} />}
                        </button>
                    </form>
                </div>
            </div>
        </div>
    );
}
