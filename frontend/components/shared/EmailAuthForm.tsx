"use client";

import { useRef, useState } from "react";
import HCaptcha from "@hcaptcha/react-hcaptcha";
import { useRouter } from "next/navigation";
import { useAuth } from "@/contexts/AuthContext";

const HCAPTCHA_SITE_KEY = process.env.NEXT_PUBLIC_HCAPTCHA_SITE_KEY;

type Props = {
    mode: "login" | "register";
    role: "doctor" | "patient";
    /** Lets the parent page hold off its "already signed in" redirect while a request is in flight. */
    onPending?: (pending: boolean) => void;
};

const inputStyle = { borderColor: "#E5E7EB", background: "#FFFFFF", color: "#000000" };
const labelStyle = { color: "#000000" };

export function EmailAuthForm({ mode, role, onPending }: Props) {
    const { login, register } = useAuth();
    const router = useRouter();
    const [name, setName] = useState("");
    const [email, setEmail] = useState("");
    const [password, setPassword] = useState("");
    const [confirm, setConfirm] = useState("");
    const [error, setError] = useState("");
    const [notice, setNotice] = useState("");
    const [loading, setLoading] = useState(false);
    const [captchaToken, setCaptchaToken] = useState("");
    const captchaRef = useRef<HCaptcha>(null);

    const isRegister = mode === "register";

    const handleSubmit = async (e: React.FormEvent) => {
        e.preventDefault();
        setError("");
        setNotice("");

        if (isRegister) {
            if (!name.trim()) return setError("Please enter your full name.");
            if (password.length < 8) return setError("Password must be at least 8 characters.");
            if (password !== confirm) return setError("Passwords do not match.");
        }

        if (HCAPTCHA_SITE_KEY && !captchaToken) return setError("Please complete the captcha.");

        setLoading(true);
        onPending?.(true);
        let navigating = false;
        try {
            const cleanEmail = email.trim();
            if (isRegister) {
                const { data, error: regError } = await register(cleanEmail, password, name.trim(), { role }, captchaToken || undefined);
                if (regError) {
                    setError(regError.message || "Registration failed. Please try again.");
                } else if (!data?.session) {
                    setNotice("Account created. Check your email to confirm your address, then sign in.");
                } else {
                    navigating = true; // keep the parent's redirect suppressed until the page unmounts
                    router.push("/auth/complete-profile");
                }
            } else {
                const { error: loginError } = await login(cleanEmail, password, role, captchaToken || undefined);
                if (loginError) setError(loginError.message || "Sign in failed. Please try again.");
                // On success the page's auth effect redirects to the right dashboard.
            }
        } finally {
            // hCaptcha tokens are single-use: get a fresh one for the next attempt.
            captchaRef.current?.resetCaptcha();
            setCaptchaToken("");
            setLoading(false);
            if (!navigating) onPending?.(false);
        }
    };

    return (
        <form onSubmit={handleSubmit} className="space-y-4">
            {error && (
                <div className="p-3 border text-sm rounded" style={{ borderColor: "#FCA5A5", background: "#FEF2F2", color: "#DC2626" }}>
                    {error}
                </div>
            )}
            {notice && (
                <div className="p-3 border text-sm rounded" style={{ borderColor: "#86EFAC", background: "#F0FDF4", color: "#1B7D3A" }}>
                    {notice}
                </div>
            )}

            {isRegister && (
                <div>
                    <label className="block text-sm font-medium mb-1" style={labelStyle} htmlFor="rc-name">Full name</label>
                    <input
                        id="rc-name"
                        type="text"
                        autoComplete="name"
                        required
                        value={name}
                        onChange={(e) => setName(e.target.value)}
                        className="w-full h-11 px-3 border rounded"
                        style={inputStyle}
                    />
                </div>
            )}

            <div>
                <label className="block text-sm font-medium mb-1" style={labelStyle} htmlFor="rc-email">Email</label>
                <input
                    id="rc-email"
                    type="email"
                    autoComplete="email"
                    required
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    className="w-full h-11 px-3 border rounded"
                    style={inputStyle}
                />
            </div>

            <div>
                <label className="block text-sm font-medium mb-1" style={labelStyle} htmlFor="rc-password">Password</label>
                <input
                    id="rc-password"
                    type="password"
                    autoComplete={isRegister ? "new-password" : "current-password"}
                    required
                    minLength={isRegister ? 8 : undefined}
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    className="w-full h-11 px-3 border rounded"
                    style={inputStyle}
                />
            </div>

            {isRegister && (
                <div>
                    <label className="block text-sm font-medium mb-1" style={labelStyle} htmlFor="rc-confirm">Confirm password</label>
                    <input
                        id="rc-confirm"
                        type="password"
                        autoComplete="new-password"
                        required
                        value={confirm}
                        onChange={(e) => setConfirm(e.target.value)}
                        className="w-full h-11 px-3 border rounded"
                        style={inputStyle}
                    />
                </div>
            )}

            {HCAPTCHA_SITE_KEY && (
                <HCaptcha
                    ref={captchaRef}
                    sitekey={HCAPTCHA_SITE_KEY}
                    onVerify={setCaptchaToken}
                    onExpire={() => setCaptchaToken("")}
                />
            )}

            <button
                type="submit"
                disabled={loading}
                className="w-full h-11 font-medium rounded transition-colors"
                style={{
                    background: loading ? "#9CA3AF" : "#1B7D3A",
                    color: "#FFFFFF",
                    cursor: loading ? "not-allowed" : "pointer",
                }}
            >
                {loading ? (isRegister ? "Creating account..." : "Signing in...") : isRegister ? "Create account" : "Sign in"}
            </button>

            <div className="flex items-center gap-3" aria-hidden="true">
                <div className="flex-1 h-px" style={{ background: "#E5E7EB" }} />
                <span className="text-xs" style={{ color: "#4B5563" }}>or</span>
                <div className="flex-1 h-px" style={{ background: "#E5E7EB" }} />
            </div>
        </form>
    );
}
