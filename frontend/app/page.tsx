"use client";

import { useEffect, useState, type MouseEvent } from "react";
import Link from "next/link";
import { ArrowRight, Leaf, ShieldCheck, FlaskConical, BookOpenText, Stethoscope, User2, Database, Activity, ChevronRight } from "lucide-react";
import { motion, AnimatePresence } from "framer-motion";
import { RasaCareLogo } from "@/components/shared/RasaCareLogo";
import { PAPER_LABELS, liveCount } from "@/lib/paperFacts";
import { api } from "@/lib/api";

// ── Design tokens ──────────────────────────────────────────────────────────
const colors = {
  ink: "#0F0F0F",
  surface: "#FAFAFA",
  surfaceDark: "#F3F1EE",
  brand: "#0D7B5A",
  brandLight: "#E8F3F0",
  accent: "#D97706",
  accentLight: "#FEF3E2",
  muted: "#78716C",
  border: "#E5E0D8",
};

// ── Feature cards ──────────────────────────────────────────────────────────
const features = [
    {
        icon: Leaf,
        title: "Prakriti Assessment",
        desc: "Capture constitutional type and clinical conditions in seconds.",
    },
    {
        icon: FlaskConical,
        title: "AI Diet Generation",
        desc: "Ranked food recommendations aligned with Ayurvedic principles.",
    },
    {
        icon: BookOpenText,
        title: "Prescription & PDFs",
        desc: "Printable plans patients can take home and follow immediately.",
    },
    {
        icon: ShieldCheck,
        title: "Audit-Ready Records",
        desc: "HIPAA-aligned prescription history and patient follow-up tracking.",
    },
];

type LiveCounts = { herbs: number; recipes: number } | null;
const buildStats = (live: LiveCounts) => [
    { val: PAPER_LABELS.dietPlanAccuracy, label: "Diet-plan accuracy" },
    { val: PAPER_LABELS.prakritiAccuracy, label: "Prakriti classifier accuracy" },
    { val: liveCount(live?.herbs), label: "Herbs in library" },
    { val: PAPER_LABELS.kgHerbNodes, label: "Herb nodes in knowledge graph" },
    { val: PAPER_LABELS.kgRelationships, label: "Knowledge-graph relationships" },
    { val: liveCount(live?.recipes), label: "Recipes & preparations" },
    { val: PAPER_LABELS.constraintHandlers, label: "Constraint handlers" },
];

const howItWorks = [
    {
        icon: Stethoscope,
        no: "01",
        title: "Assess",
        desc: "Practitioner captures constitution and clinical conditions.",
    },
    {
        icon: Database,
        no: "02",
        title: "Generate",
        desc: "AI produces ranked diet prescriptions in seconds.",
    },
    {
        icon: Activity,
        no: "03",
        title: "Prescribe",
        desc: "Generate PDF and patient tracking begins.",
    },
];

const portalJourneys = [
    {
        audience: "Doctor Portal",
        title: "Generate & manage prescriptions.",
        desc: "Link patients, complete Prakriti assessment, generate ranked diet charts, and track follow-up visits.",
        steps: ["Patient linking", "Prakriti assessment", "Diet chart generation", "Prescription tracking"],
    },
    {
        audience: "Patient Portal",
        title: "Access prescribed diet plans.",
        desc: "View the diet chart your doctor generated and download it as a PDF for offline reference.",
        steps: ["View Diet Chart", "Download PDF", "Track Progress", "Schedule Follow-up"],
    },
];

const footerGroups = [
    {
        title: "Product",
        links: [
            { label: "Features", href: "#capabilities" },
            { label: "How It Works", href: "#workflow" },
            { label: "Portals", href: "#portals" },
        ],
    },
    {
        title: "Access",
        links: [
            { label: "Doctor Login", href: "/login" },
            { label: "Patient Login", href: "/login" },
            { label: "Create Account", href: "/register" },
        ],
    },
    {
        title: "About",
        links: [
            { label: `${PAPER_LABELS.dietPlanAccuracy} accuracy`, href: "#signals" },
            { label: "HIPAA-compliant", href: "#signals" },
            { label: "Clinical Support", href: "#signals" },
        ],
    },
];

// ── Motion components ────────────────────────────────────────────────────────

function CTAButton({ href, label, variant = "primary" }: { href: string; label: string; variant?: "primary" | "secondary" }) {
    return (
        <motion.div whileHover={{ scale: 1.02 }} whileTap={{ scale: 0.98 }} transition={{ type: "spring", stiffness: 200, damping: 20 }}>
            <Link
                href={href}
                className="inline-flex items-center gap-2 rounded-lg px-6 py-3 font-semibold transition-all"
                style={{
                    background: variant === "primary" ? colors.brand : "transparent",
                    color: variant === "primary" ? "white" : colors.brand,
                    border: variant === "secondary" ? `1.5px solid ${colors.brand}` : "none",
                }}
            >
                {label}
                {variant === "primary" && <ArrowRight size={16} strokeWidth={2.5} />}
            </Link>
        </motion.div>
    );
}

export default function Home() {
    const [liveCounts, setLiveCounts] = useState<LiveCounts>(null);
    useEffect(() => {
        api.getLiveCounts().then(setLiveCounts).catch(() => setLiveCounts(null));
    }, []);
    const stats = buildStats(liveCounts);
    const handleHomeLogoClick = (event: MouseEvent<HTMLAnchorElement>) => {
        event.preventDefault();
        window.history.pushState(null, "", "/#top");
        window.scrollTo({ top: 0, behavior: "smooth" });
    };

    return (
        <main
            id="top"
            className="relative overflow-x-hidden scroll-smooth"
            style={{ background: colors.surface, color: colors.ink }}
        >
            {/* ── Navbar ──────────────────────────────────────────────────────── */}
            <nav
                className="fixed inset-x-0 top-0 z-50 flex items-center justify-between px-6 py-4 sm:px-10 lg:px-16"
                style={{
                    background: `${colors.surface}E8`,
                    backdropFilter: "blur(12px)",
                    borderBottom: `1px solid ${colors.border}`,
                }}
            >
                <Link href="/#top" onClick={handleHomeLogoClick} className="flex items-center gap-2.5">
                    <RasaCareLogo size="md" onDark={false} showTagline={false} />
                </Link>
                <div className="flex items-center gap-3">
                    <Link
                        href="/login"
                        className="rounded-lg px-5 py-2 text-sm font-medium transition-colors"
                        style={{ color: colors.muted }}
                    >
                        Sign In
                    </Link>
                    <CTAButton href="/register" label="Register" variant="primary" />
                </div>
            </nav>

            {/* ── Hero ────────────────────────────────────────────────────────── */}
            <section className="relative pt-40 pb-20 px-6 sm:px-10 lg:px-16">
                <div className="max-w-3xl">
                    <motion.div
                        initial={{ opacity: 0, y: 20 }}
                        animate={{ opacity: 1, y: 0 }}
                        transition={{ duration: 0.6 }}
                    >
                        <div
                            className="inline-flex items-center gap-2 rounded-full px-4 py-2 mb-8 text-xs font-semibold tracking-wide"
                            style={{ background: colors.brandLight, color: colors.brand }}
                        >
                            Ayurvedic Clinical Intelligence
                        </div>
                        <h1
                            className="text-5xl sm:text-6xl font-bold leading-tight tracking-tight mb-4"
                            style={{ fontFamily: "var(--font-geist-sans, system-ui)", color: colors.ink }}
                        >
                            Ranked diet prescriptions in seconds.
                        </h1>
                        <p
                            className="text-lg leading-relaxed mb-4 max-w-xl"
                            style={{ color: colors.muted }}
                        >
                            Ayurvedic diet intelligence for practitioners
                        </p>
                        <p
                            className="text-base leading-relaxed mb-8 max-w-xl"
                            style={{ color: colors.muted }}
                        >
                            Clinical decision support for Prakriti-aligned nutrition. HIPAA-compliant prescriptions and patient tracking.
                        </p>
                        <div className="flex flex-wrap gap-4">
                            <CTAButton href="/register" label="Get Started" variant="primary" />
                            <CTAButton href="/login" label="Practitioner Login" variant="secondary" />
                        </div>
                    </motion.div>
                </div>
            </section>

            {/* ── Stats ───────────────────────────────────────────────────────── */}
            <section
                id="signals"
                className="relative py-16 px-6 sm:px-10 lg:px-16"
                style={{ background: colors.brandLight, borderTop: `1px solid ${colors.border}` }}
            >
                <div className="max-w-7xl mx-auto">
                    <motion.div
                        className="grid grid-cols-2 md:grid-cols-4 lg:grid-cols-7 gap-4"
                        initial={{ opacity: 0 }}
                        whileInView={{ opacity: 1 }}
                        transition={{ staggerChildren: 0.05 }}
                        viewport={{ once: true }}
                    >
                        {stats.map(({ val, label }, idx) => (
                            <motion.div
                                key={label}
                                className="text-center"
                                initial={{ opacity: 0, y: 10 }}
                                whileInView={{ opacity: 1, y: 0 }}
                                transition={{ delay: idx * 0.05 }}
                                viewport={{ once: true }}
                            >
                                <p className="font-semibold text-2xl" style={{ color: colors.brand }}>
                                    {val}
                                </p>
                                <p className="text-xs mt-1" style={{ color: colors.muted }}>
                                    {label}
                                </p>
                            </motion.div>
                        ))}
                    </motion.div>
                </div>
            </section>

            {/* ── Features ────────────────────────────────────────────────────── */}
            <section id="capabilities" className="relative py-20 px-6 sm:px-10 lg:px-16">
                <div className="max-w-7xl mx-auto">
                    <motion.div
                        className="mb-16"
                        initial={{ opacity: 0, y: 20 }}
                        whileInView={{ opacity: 1, y: 0 }}
                        transition={{ duration: 0.5 }}
                        viewport={{ once: true }}
                    >
                        <h2 className="text-4xl font-bold mb-4" style={{ fontFamily: "var(--font-geist-sans, system-ui)" }}>
                            Built for clinical excellence
                        </h2>
                        <p className="text-lg" style={{ color: colors.muted, maxWidth: "60ch" }}>
                            Every feature is purpose-built for the Ayurvedic clinical workflow.
                        </p>
                    </motion.div>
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
                                className="rounded-xl p-6 transition-all"
                                style={{ background: colors.surfaceDark, border: `1px solid ${colors.border}` }}
                                initial={{ opacity: 0, y: 15 }}
                                whileInView={{ opacity: 1, y: 0 }}
                                transition={{ delay: idx * 0.1 }}
                                viewport={{ once: true }}
                                whileHover={{ y: -4 }}
                            >
                                <div className="mb-4 inline-flex rounded-lg p-3" style={{ background: colors.brandLight }}>
                                    <Icon size={20} color={colors.brand} strokeWidth={1.5} />
                                </div>
                                <h3 className="font-semibold text-lg mb-2">{title}</h3>
                                <p className="text-sm" style={{ color: colors.muted }}>
                                    {desc}
                                </p>
                            </motion.div>
                        ))}
                    </motion.div>
                </div>
            </section>

            {/* ── How It Works ────────────────────────────────────────────────── */}
            <section
                id="workflow"
                className="relative py-20 px-6 sm:px-10 lg:px-16"
                style={{ background: colors.surfaceDark, borderTop: `1px solid ${colors.border}` }}
            >
                <div className="max-w-7xl mx-auto">
                    <motion.div
                        className="mb-16"
                        initial={{ opacity: 0, y: 20 }}
                        whileInView={{ opacity: 1, y: 0 }}
                        viewport={{ once: true }}
                    >
                        <h2 className="text-4xl font-bold mb-4" style={{ fontFamily: "var(--font-geist-sans, system-ui)" }}>
                            How it works
                        </h2>
                    </motion.div>
                    <motion.div
                        className="space-y-6"
                        initial={{ opacity: 0 }}
                        whileInView={{ opacity: 1 }}
                        transition={{ staggerChildren: 0.15 }}
                        viewport={{ once: true }}
                    >
                        {howItWorks.map(({ icon: Icon, no, title, desc }, idx) => (
                            <motion.div
                                key={no}
                                className="flex gap-6 items-start"
                                initial={{ opacity: 0, x: -20 }}
                                whileInView={{ opacity: 1, x: 0 }}
                                transition={{ delay: idx * 0.15 }}
                                viewport={{ once: true }}
                            >
                                <div className="flex-shrink-0">
                                    <div
                                        className="flex items-center justify-center w-16 h-16 rounded-lg"
                                        style={{ background: colors.brandLight }}
                                    >
                                        <Icon size={24} color={colors.brand} strokeWidth={1.5} />
                                    </div>
                                </div>
                                <div className="flex-1">
                                    <p className="text-xs font-semibold tracking-wide mb-1" style={{ color: colors.brand }}>
                                        Step {no}
                                    </p>
                                    <h3 className="font-semibold text-xl mb-2">{title}</h3>
                                    <p style={{ color: colors.muted }}>{desc}</p>
                                </div>
                            </motion.div>
                        ))}
                    </motion.div>
                </div>
            </section>

            {/* ── Portals ─────────────────────────────────────────────────────── */}
            <section id="portals" className="relative py-20 px-6 sm:px-10 lg:px-16">
                <div className="max-w-7xl mx-auto">
                    <motion.div
                        className="mb-16"
                        initial={{ opacity: 0, y: 20 }}
                        whileInView={{ opacity: 1, y: 0 }}
                        viewport={{ once: true }}
                    >
                        <h2 className="text-4xl font-bold mb-4" style={{ fontFamily: "var(--font-geist-sans, system-ui)" }}>
                            One platform for practitioners and patients
                        </h2>
                        <p className="text-lg" style={{ color: colors.muted, maxWidth: "60ch" }}>
                            Separate workflows keep clinical authorship with doctors while giving patients access to their prescribed plans.
                        </p>
                    </motion.div>
                    <motion.div
                        className="grid grid-cols-1 lg:grid-cols-2 gap-6"
                        initial={{ opacity: 0 }}
                        whileInView={{ opacity: 1 }}
                        transition={{ staggerChildren: 0.15 }}
                        viewport={{ once: true }}
                    >
                        {portalJourneys.map(({ audience, title, desc, steps }, idx) => (
                            <motion.div
                                key={audience}
                                className="rounded-xl p-8"
                                style={{ background: colors.surfaceDark, border: `1px solid ${colors.border}` }}
                                initial={{ opacity: 0, y: 20 }}
                                whileInView={{ opacity: 1, y: 0 }}
                                transition={{ delay: idx * 0.15 }}
                                viewport={{ once: true }}
                            >
                                <div className="inline-flex items-center gap-2 rounded-full px-3 py-1 mb-6 text-xs font-semibold" style={{ background: colors.brandLight, color: colors.brand }}>
                                    {audience === "Doctor Portal" ? <Stethoscope size={14} /> : <User2 size={14} />}
                                    {audience}
                                </div>
                                <h3 className="text-2xl font-semibold mb-3">{title}</h3>
                                <p className="mb-6" style={{ color: colors.muted }}>
                                    {desc}
                                </p>
                                <div className="grid grid-cols-2 gap-3">
                                    {steps.map((step) => (
                                        <div
                                            key={step}
                                            className="rounded-lg px-3 py-3 text-center text-sm font-medium flex items-center justify-center"
                                            style={{ background: colors.brandLight, color: colors.brand }}
                                        >
                                            {step}
                                        </div>
                                    ))}
                                </div>
                            </motion.div>
                        ))}
                    </motion.div>
                </div>
            </section>

            {/* ── Final CTA ───────────────────────────────────────────────────── */}
            <section
                className="relative py-16 px-6 sm:px-10 lg:px-16"
                style={{ background: colors.accent, borderTop: `1px solid ${colors.border}` }}
            >
                <div className="max-w-7xl mx-auto flex flex-col lg:flex-row lg:items-center justify-between gap-8">
                    <motion.div
                        initial={{ opacity: 0, x: -20 }}
                        whileInView={{ opacity: 1, x: 0 }}
                        viewport={{ once: true }}
                    >
                        <h2 className="text-3xl font-bold text-white mb-2" style={{ fontFamily: "var(--font-geist-sans, system-ui)" }}>
                            Ready to transform clinical nutrition?
                        </h2>
                        <p className="text-white/80">
                            Start generating Prakriti-aligned diet plans today.
                        </p>
                    </motion.div>
                    <motion.div
                        className="flex-shrink-0 flex gap-4"
                        initial={{ opacity: 0, x: 20 }}
                        whileInView={{ opacity: 1, x: 0 }}
                        viewport={{ once: true }}
                    >
                        <Link
                            href="/register"
                            className="inline-flex items-center gap-2 rounded-lg px-6 py-3 font-semibold bg-white text-amber-700 hover:bg-white/90 transition-colors"
                        >
                            Get Started
                            <ArrowRight size={16} strokeWidth={2.5} />
                        </Link>
                        <Link
                            href="/login"
                            className="inline-flex items-center gap-2 rounded-lg px-6 py-3 font-semibold border-2 border-white text-white hover:bg-white/10 transition-colors"
                        >
                            Sign In
                        </Link>
                    </motion.div>
                </div>
            </section>

            {/* ── Footer ──────────────────────────────────────────────────────── */}
            <footer
                className="py-12 px-6 sm:px-10 lg:px-16"
                style={{ background: colors.surfaceDark, borderTop: `1px solid ${colors.border}` }}
            >
                <div className="max-w-7xl mx-auto">
                    <div className="grid grid-cols-1 lg:grid-cols-[1.25fr_repeat(3,1fr)] gap-8 mb-8">
                        <div>
                            <div className="flex items-center gap-2 mb-4">
                                <RasaCareLogo size="sm" onDark={false} showTagline={false} />
                            </div>
                            <p className="text-sm" style={{ color: colors.muted, maxWidth: "40ch" }}>
                                Doctor-prescribable Ayurvedic clinical diet intelligence for Prakriti-aware nutrition.
                            </p>
                        </div>
                        {footerGroups.map((group) => (
                            <div key={group.title}>
                                <h3 className="text-xs font-semibold uppercase tracking-wide mb-4" style={{ color: colors.brand }}>
                                    {group.title}
                                </h3>
                                <ul className="space-y-3">
                                    {group.links.map((link) => (
                                        <li key={link.label}>
                                            <Link href={link.href} className="text-sm hover:text-opacity-100 transition-opacity" style={{ color: colors.muted }}>
                                                {link.label}
                                            </Link>
                                        </li>
                                    ))}
                                </ul>
                            </div>
                        ))}
                    </div>
                    <div
                        className="pt-8 text-xs flex flex-col sm:flex-row sm:items-center justify-between gap-4"
                        style={{ borderTop: `1px solid ${colors.border}`, color: colors.muted }}
                    >
                        <p>
                            RasaCare supports clinical decision-making and does not replace practitioner judgment.
                        </p>
                        <p>© 2025 RasaCare · v1.0</p>
                    </div>
                </div>
            </footer>
        </main>
    );
}
