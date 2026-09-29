"use client";

import { useEffect, useState, type MouseEvent } from "react";
import Link from "next/link";
import { ArrowRight, Leaf, ShieldCheck, FlaskConical, BookOpenText, Stethoscope, User2, Database, Activity } from "lucide-react";
import { motion } from "framer-motion";
import { RasaCareLogo } from "@/components/shared/RasaCareLogo";
import { PAPER_LABELS, liveCount } from "@/lib/paperFacts";
import { api } from "@/lib/api";

// ── Design tokens: professional, high-contrast ─────────────────────────────
const colors = {
  ink: "#000000",
  surface: "#FFFFFF",
  surfaceAlt: "#F5F5F5",
  primary: "#1B7D3A",     // Clinical green
  secondary: "#2D5016",   // Deep green
  accent: "#D97706",      // Saffron
  muted: "#333333",       // Dark gray for text
  border: "#CCCCCC",
  lightGray: "#EEEEEE",
};

const features = [
    {
        icon: Leaf,
        title: "Prakriti Assessment",
        desc: "Document constitutional type and clinical conditions. Structured assessment takes 90 seconds.",
    },
    {
        icon: FlaskConical,
        title: "Diet Recommendations",
        desc: "System generates ranked food list aligned with Ayurvedic principles. Results are clinically actionable.",
    },
    {
        icon: BookOpenText,
        title: "Patient Documentation",
        desc: "PDF prescriptions generated. Patients receive printable plans they can follow daily.",
    },
    {
        icon: ShieldCheck,
        title: "HIPAA Compliance",
        desc: "All records audit-logged. Patient privacy enforced. Designed for clinical workflows.",
    },
];

type LiveCounts = { herbs: number; recipes: number } | null;
const buildStats = (live: LiveCounts) => [
    { val: PAPER_LABELS.dietPlanAccuracy, label: "Diet plan accuracy" },
    { val: PAPER_LABELS.prakritiAccuracy, label: "Classifier accuracy" },
    { val: liveCount(live?.herbs), label: "Herbs indexed" },
    { val: PAPER_LABELS.kgHerbNodes, label: "Knowledge graph nodes" },
    { val: PAPER_LABELS.kgRelationships, label: "Relations mapped" },
    { val: liveCount(live?.recipes), label: "Recipes in system" },
    { val: PAPER_LABELS.constraintHandlers, label: "Constraint rules" },
];

const workflow = [
    {
        icon: Stethoscope,
        step: "1",
        title: "Assess Patient",
        desc: "Practitioner enters constitution type and clinical presentation.",
    },
    {
        icon: Database,
        step: "2",
        title: "Generate Plan",
        desc: "System produces ranked diet chart in 8 seconds.",
    },
    {
        icon: Activity,
        step: "3",
        title: "Distribute",
        desc: "Generate PDF. Patient receives prescription. Tracking starts.",
    },
];

const portals = [
    {
        role: "Doctor",
        title: "Generate prescriptions. Manage patients.",
        features: ["Patient linking", "Assessment forms", "Diet chart generation", "Follow-up tracking"],
    },
    {
        role: "Patient",
        title: "Access prescribed diets. Download PDFs.",
        features: ["View chart", "Download PDF", "Track adherence", "View history"],
    },
];

const footerLinks = [
    {
        section: "Product",
        items: [
            { label: "Features", href: "#capabilities" },
            { label: "How it works", href: "#workflow" },
            { label: "Portals", href: "#portals" },
        ],
    },
    {
        section: "Access",
        items: [
            { label: "Doctor login", href: "/login" },
            { label: "Patient login", href: "/login" },
            { label: "Sign up", href: "/register" },
        ],
    },
    {
        section: "Legal",
        items: [
            { label: "Privacy policy", href: "/privacy" },
            { label: "Terms of service", href: "/terms" },
        ],
    },
];

function CountUpNumber({ value, style }: { value: string; style: React.CSSProperties }) {
    const [displayValue, setDisplayValue] = useState(value);

    useEffect(() => {
        const numValue = parseInt(value.replace(/[^0-9]/g, ''), 10);
        if (isNaN(numValue)) {
            setDisplayValue(value);
            return;
        }

        let current = 0;
        const increment = Math.ceil(numValue / 30);
        const interval = setInterval(() => {
            current += increment;
            if (current >= numValue) {
                setDisplayValue(value);
                clearInterval(interval);
            } else {
                setDisplayValue(current.toString());
            }
        }, 30);

        return () => clearInterval(interval);
    }, [value]);

    return (
        <p className="font-bold text-2xl" style={style}>
            {displayValue}
        </p>
    );
}

function Button({ href, label, variant = "primary", icon: Icon }:
  { href: string; label: string; variant?: "primary" | "secondary"; icon?: React.ElementType }) {
    return (
        <Link
            href={href}
            className="inline-flex items-center gap-2 px-5 py-3 font-medium transition-colors border"
            style={{
                background: variant === "primary" ? colors.primary : colors.surface,
                color: variant === "primary" ? colors.surface : colors.primary,
                borderColor: variant === "primary" ? colors.primary : colors.primary,
            }}
        >
            {label}
            {Icon && <Icon size={16} strokeWidth={2} />}
        </Link>
    );
}

export default function Home() {
    const [liveCounts, setLiveCounts] = useState<LiveCounts>(null);
    useEffect(() => {
        // Show the last known counts instantly, then refresh from the API.
        try {
            const cached = window.localStorage.getItem("rcLiveCounts");
            if (cached) setLiveCounts(JSON.parse(cached));
        } catch { /* storage unavailable or corrupt: ignore */ }

        api.getLiveCounts()
            .then((counts) => {
                setLiveCounts(counts);
                try { window.localStorage.setItem("rcLiveCounts", JSON.stringify(counts)); } catch { /* ignore */ }
            })
            .catch(() => { /* keep cached value, if any */ });
    }, []);
    const stats = buildStats(liveCounts);

    const handleHomeClick = (e: MouseEvent<HTMLAnchorElement>) => {
        e.preventDefault();
        window.scrollTo({ top: 0, behavior: "smooth" });
    };

    return (
        <main style={{ background: colors.surface, color: colors.ink }}>
            {/* ── Navigation ────────────────────────────────────────────────── */}
            <nav
                className="sticky top-0 z-40 flex items-center justify-between px-6 py-4 border-b"
                style={{ borderColor: colors.border, background: colors.surface }}
            >
                <Link href="/" onClick={handleHomeClick} className="flex items-center gap-2">
                    <RasaCareLogo size="md" onDark={false} showTagline={false} />
                </Link>
                <div className="flex items-center gap-3">
                    <Link href="/login" className="px-4 py-2 text-sm transition-colors" style={{ color: colors.muted }}>
                        Sign in
                    </Link>
                    <Button href="/register" label="Sign up" variant="primary" />
                </div>
            </nav>

            {/* ── Hero with Metrics ─────────────────────────────────────────── */}
            <section className="px-6 py-32 sm:px-10 lg:px-16" style={{ background: colors.surface }}>
                <div className="max-w-6xl mx-auto">
                    <motion.div
                        initial={{ opacity: 0, y: 20 }}
                        animate={{ opacity: 1, y: 0 }}
                        transition={{ duration: 0.5 }}
                        className="max-w-3xl"
                    >
                        <h1
                            className="text-5xl sm:text-6xl font-bold tracking-tight mb-6"
                            style={{ fontFamily: "'Courier Prime', monospace", color: colors.ink, letterSpacing: "-0.02em" }}
                        >
                            Ayurvedic diet prescriptions for clinical practice.
                        </h1>
                        <p className="text-lg mb-8" style={{ color: "#333333", maxWidth: "55ch" }}>
                            RasaCare generates ranked diet plans aligned with Prakriti. System produces clinically actionable recommendations in seconds. Designed for practitioners. HIPAA-compliant.
                        </p>
                        <div className="flex gap-4 mb-16">
                            <Button href="/register" label="Get started" variant="primary" icon={ArrowRight} />
                            <Button href="/login" label="Practitioner login" variant="secondary" />
                        </div>
                    </motion.div>

                    {/* Metrics Grid */}
                    <motion.div
                        className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-7 gap-6"
                        initial={{ opacity: 0, y: 15 }}
                        whileInView={{ opacity: 1, y: 0 }}
                        transition={{ delay: 0.2 }}
                        viewport={{ once: true }}
                    >
                        {stats.map(({ val, label }, idx) => (
                            <motion.div
                                key={label}
                                initial={{ opacity: 0, y: 10 }}
                                whileInView={{ opacity: 1, y: 0 }}
                                transition={{ delay: 0.2 + idx * 0.05 }}
                                viewport={{ once: true }}
                            >
                                <CountUpNumber value={val} style={{ color: colors.primary }} />
                                <p className="text-xs mt-2" style={{ color: colors.muted }}>
                                    {label}
                                </p>
                            </motion.div>
                        ))}
                    </motion.div>
                </div>
            </section>

            {/* ── Section Divider ───────────────────────────────────────────── */}
            <div className="flex items-center gap-4 px-6 py-12 sm:px-10 lg:px-16" style={{ background: colors.surface }}>
                <div className="flex-1" style={{ height: "1px", background: colors.border }} />
                <div
                    className="w-3 h-3"
                    style={{ background: colors.primary, borderRadius: "50%" }}
                />
                <div className="flex-1" style={{ height: "1px", background: colors.border }} />
            </div>

            {/* ── Capabilities ──────────────────────────────────────────────── */}
            <section id="capabilities" className="px-6 py-16 sm:px-10 lg:px-16">
                <div className="max-w-6xl mx-auto">
                    <div className="mb-16">
                        <h2 className="text-4xl font-bold mb-4" style={{ fontFamily: "'Courier Prime', monospace", color: colors.ink }}>
                            Core capabilities
                        </h2>
                        <p className="text-lg" style={{ color: colors.muted, maxWidth: "60ch" }}>
                            Built specifically for Ayurvedic clinical workflows. Every feature addresses practitioner needs.
                        </p>
                    </div>
                    <motion.div
                        className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-6"
                        initial={{ opacity: 0 }}
                        whileInView={{ opacity: 1 }}
                        transition={{ staggerChildren: 0.1 }}
                        viewport={{ once: true }}
                    >
                        {features.map(({ icon: Icon, title, desc }, idx) => (
                            <motion.div
                                key={title}
                                className="p-6 border"
                                style={{ borderColor: colors.border, background: colors.surface }}
                                initial={{ opacity: 0, y: 15 }}
                                whileInView={{ opacity: 1, y: 0 }}
                                transition={{ delay: idx * 0.1 }}
                                viewport={{ once: true }}
                            >
                                <Icon size={24} style={{ color: colors.primary }} strokeWidth={1.5} className="mb-4" />
                                <h3 className="font-bold text-lg mb-2">{title}</h3>
                                <p className="text-sm" style={{ color: colors.muted }}>
                                    {desc}
                                </p>
                            </motion.div>
                        ))}
                    </motion.div>
                </div>
            </section>

            {/* ── Workflow ──────────────────────────────────────────────────── */}
            <section id="workflow" className="px-6 py-24 sm:px-10 lg:px-16" style={{ background: colors.lightGray, borderTop: `1px solid ${colors.border}` }}>
                <div className="max-w-6xl mx-auto">
                    <div className="mb-16">
                        <h2 className="text-4xl font-bold mb-4" style={{ fontFamily: "'Courier Prime', monospace", color: colors.ink }}>
                            How it works
                        </h2>
                    </div>
                    <motion.div
                        className="space-y-8"
                        initial={{ opacity: 0 }}
                        whileInView={{ opacity: 1 }}
                        transition={{ staggerChildren: 0.15 }}
                        viewport={{ once: true }}
                    >
                        {workflow.map(({ icon: Icon, step, title, desc }, idx) => (
                            <motion.div
                                key={step}
                                className="flex gap-6 items-start"
                                initial={{ opacity: 0, x: -20 }}
                                whileInView={{ opacity: 1, x: 0 }}
                                transition={{ delay: idx * 0.15 }}
                                viewport={{ once: true }}
                            >
                                <div className="flex-shrink-0 w-12 h-12 border flex items-center justify-center font-bold" style={{ borderColor: colors.primary, color: colors.primary }}>
                                    {step}
                                </div>
                                <div className="flex-1">
                                    <h3 className="font-bold text-lg mb-2">{title}</h3>
                                    <p style={{ color: colors.muted }}>{desc}</p>
                                </div>
                            </motion.div>
                        ))}
                    </motion.div>
                </div>
            </section>

            {/* ── Portals ───────────────────────────────────────────────────── */}
            <section id="portals" className="px-6 py-24 sm:px-10 lg:px-16">
                <div className="max-w-6xl mx-auto">
                    <div className="mb-16">
                        <h2 className="text-4xl font-bold mb-4" style={{ fontFamily: "'Courier Prime', monospace", color: colors.ink }}>
                            Two portals. One system.
                        </h2>
                        <p className="text-lg" style={{ color: colors.muted, maxWidth: "60ch" }}>
                            Doctors author prescriptions. Patients access their diet plans.
                        </p>
                    </div>
                    <motion.div
                        className="grid grid-cols-1 lg:grid-cols-2 gap-6"
                        initial={{ opacity: 0 }}
                        whileInView={{ opacity: 1 }}
                        transition={{ staggerChildren: 0.15 }}
                        viewport={{ once: true }}
                    >
                        {portals.map(({ role, title, features: featureList }, idx) => (
                            <motion.div
                                key={role}
                                className="p-8 border"
                                style={{ borderColor: colors.border, background: colors.surface }}
                                initial={{ opacity: 0, y: 20 }}
                                whileInView={{ opacity: 1, y: 0 }}
                                transition={{ delay: idx * 0.15 }}
                                viewport={{ once: true }}
                            >
                                <div className="inline-block px-3 py-1 text-xs font-bold border mb-6" style={{ borderColor: colors.primary, color: colors.primary }}>
                                    {role}
                                </div>
                                <h3 className="text-2xl font-bold mb-4">{title}</h3>
                                <ul className="space-y-2">
                                    {featureList.map((item) => (
                                        <li key={item} className="text-sm flex items-start gap-2" style={{ color: colors.muted }}>
                                            <span style={{ color: colors.primary }}>→</span>
                                            <span>{item}</span>
                                        </li>
                                    ))}
                                </ul>
                            </motion.div>
                        ))}
                    </motion.div>
                </div>
            </section>

            {/* ── CTA Section ───────────────────────────────────────────────── */}
            <section className="px-6 py-24 sm:px-10 lg:px-16" style={{ background: colors.accent, color: colors.ink, borderTop: `1px solid ${colors.border}` }}>
                <div className="max-w-4xl mx-auto">
                    <motion.div
                        initial={{ opacity: 0, y: 20 }}
                        whileInView={{ opacity: 1, y: 0 }}
                        viewport={{ once: true }}
                    >
                        <h2 className="text-4xl font-bold mb-4" style={{ fontFamily: "'Courier Prime', monospace", color: colors.ink }}>
                            Start generating prescriptions.
                        </h2>
                        <p className="text-lg mb-8" style={{ maxWidth: "60ch", color: colors.muted }}>
                            RasaCare is built for Ayurvedic practitioners. Create an account. Generate your first diet plan in 90 seconds.
                        </p>
                        <div className="flex gap-4">
                            <Link
                                href="/register"
                                className="inline-flex items-center gap-2 px-5 py-3 font-medium border transition-colors"
                                style={{
                                    background: colors.surface,
                                    color: colors.accent,
                                    borderColor: colors.surface,
                                }}
                            >
                                Get started
                                <ArrowRight size={16} strokeWidth={2} />
                            </Link>
                            <Link
                                href="/login"
                                className="inline-flex items-center gap-2 px-5 py-3 font-medium border transition-colors hover:bg-black/10"
                                style={{
                                    color: colors.ink,
                                    borderColor: colors.ink,
                                }}
                            >
                                Sign in
                            </Link>
                        </div>
                    </motion.div>
                </div>
            </section>

            {/* ── Footer ────────────────────────────────────────────────────── */}
            <footer className="px-6 py-12 sm:px-10 lg:px-16" style={{ background: colors.lightGray, borderTop: `1px solid ${colors.border}` }}>
                <div className="max-w-6xl mx-auto">
                    <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-8 mb-8">
                        <div>
                            <div className="mb-4">
                                <RasaCareLogo size="sm" onDark={false} showTagline={false} />
                            </div>
                            <p className="text-sm" style={{ color: colors.muted, maxWidth: "40ch" }}>
                                Clinical diet intelligence for Ayurvedic practitioners.
                            </p>
                        </div>
                        {footerLinks.map((group) => (
                            <div key={group.section}>
                                <h4 className="text-xs font-bold uppercase tracking-widest mb-4" style={{ color: colors.primary }}>
                                    {group.section}
                                </h4>
                                <ul className="space-y-2">
                                    {group.items.map((link) => (
                                        <li key={link.label}>
                                            <Link href={link.href} className="text-sm transition-colors" style={{ color: colors.muted }}>
                                                {link.label}
                                            </Link>
                                        </li>
                                    ))}
                                </ul>
                            </div>
                        ))}
                    </div>
                    <div className="pt-8 border-t text-xs" style={{ borderColor: colors.border, color: colors.muted }}>
                        <p>© 2025 RasaCare. Clinical decision support—not a substitute for medical judgment.</p>
                    </div>
                </div>
            </footer>
        </main>
    );
}
