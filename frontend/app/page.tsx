"use client";

import { useEffect, useState, type MouseEvent } from "react";
import Link from "next/link";
import { ArrowRight, Leaf, ShieldCheck, FlaskConical, BookOpenText, Stethoscope, User2, Database, Activity } from "lucide-react";
import { motion, AnimatePresence } from "framer-motion";
import { RasaCareLogo } from "@/components/shared/RasaCareLogo";
import { PAPER_LABELS, liveCount } from "@/lib/paperFacts";
import { api } from "@/lib/api";

// ── Feature cards ──────────────────────────────────────────────────────────
const features = [
    {
        icon: Leaf,
        title: "Dosha Intelligence",
        desc: "AI-driven Prakriti analysis balancing Vata, Pitta & Kapha for every patient.",
        color: "text-emerald-300",
        bg: "bg-emerald-300/10",
        border: "rgba(52,211,153,.18)",
    },
    {
        icon: FlaskConical,
        title: "Nutrient Analytics",
        desc: "Deep nutritional profiling fused with classical Ayurvedic food properties.",
        color: "text-amber-300",
        bg: "bg-amber-300/10",
        border: "rgba(251,191,36,.18)",
    },
    {
        icon: BookOpenText,
        title: "Personalised Plans",
        desc: "Printable, season-aware diet prescriptions tailored to individual constitutions.",
        color: "text-sky-300",
        bg: "bg-sky-300/10",
        border: "rgba(125,211,252,.18)",
    },
    {
        icon: ShieldCheck,
        title: "Clinical-Grade Records",
        desc: "Secure patient management, prescription logs, and audit-ready history.",
        color: "text-violet-300",
        bg: "bg-violet-300/10",
        border: "rgba(196,181,253,.18)",
    },
];

type LiveCounts = { herbs: number; recipes: number } | null;
const buildStats = (live: LiveCounts) => [
    { val: PAPER_LABELS.dietPlanAccuracy, label: "Diet-plan accuracy (internal 16-profile evaluation)" },
    { val: PAPER_LABELS.prakritiAccuracy, label: "Prakriti classifier accuracy (holdout)" },
    { val: liveCount(live?.herbs), label: "Herbs in library" },
    { val: PAPER_LABELS.kgHerbNodes, label: "Herb nodes in knowledge graph" },
    { val: PAPER_LABELS.kgRelationships, label: "Knowledge-graph relationships" },
    { val: liveCount(live?.recipes), label: "Recipes & preparations" },
    { val: PAPER_LABELS.constraintHandlers, label: "Medical + surgical constraint handlers" },
];

const howItWorks = [
    {
        icon: Stethoscope,
        no: "01",
        title: "Prakriti Assessment",
        desc: "Practitioner captures the patient's constitutional type — Vata, Pitta, or Kapha — and maps clinical conditions.",
    },
    {
        icon: Database,
        no: "02",
        title: "AI Diet Generation",
        desc: `Foods are screened by Pathya–Apathya rules, checked by dosha, Viruddha and knowledge-graph rule engines, then ranked by a seven-signal score in which the ML model carries ${PAPER_LABELS.mlWeightPct}.`,
    },
    {
        icon: Activity,
        no: "03",
        title: "Prescription & Tracking",
        desc: "Patient views their plan, logs daily wellness, and the practitioner refines it over time.",
    },
];

const clarityQuestions = [
    {
        no: "01",
        question: "Which diet rules match this patient's Prakriti?",
        title: "Constitution-Aware Reasoning",
        desc: "Dosha balance, clinical condition, season, and food properties are evaluated together before a prescription is shown.",
        tag: "Prakriti Context",
    },
    {
        no: "02",
        question: "What should be recommended first?",
        title: "Prioritised Diet Guidance",
        desc: "The engine ranks food choices and preparations by suitability instead of leaving practitioners with a flat ingredient list.",
        tag: "Ranked Output",
    },
    {
        no: "03",
        question: "Can the recommendation be reviewed later?",
        title: "Traceable Clinical History",
        desc: "Versioned prescriptions, patient logs, and audit-ready records make each diet plan easier to monitor and refine.",
        tag: "Audit Trail",
    },
];

const intelligenceModules = [
    {
        no: "01",
        title: "Patient Intelligence",
        desc: "Profiles constitution, symptoms, allergies, history, and preferences before diet generation begins.",
        signal: "Clinical Intake",
    },
    {
        no: "02",
        title: "Ayurvedic Knowledge Base",
        desc: "Connects herbs, recipes, Rasa, Guna, Virya, Vipaka, and contraindication rules into one decision layer.",
        signal: `${PAPER_LABELS.kgHerbNodes} KG herb nodes · ${PAPER_LABELS.kgRelationships} KG relationships`,
    },
    {
        no: "03",
        title: "Diet Generation Engine",
        desc: `Produces Pathya–Apathya-aware plans for the selected protocol conditions. ${PAPER_LABELS.dietPlanAccuracyLong}; not a clinical validation.`,
        signal: `${PAPER_LABELS.dietPlanAccuracy} diet-plan accuracy (internal)`,
    },
    {
        no: "04",
        title: "Care Continuity",
        desc: "Keeps prescriptions, version history, and patient progress aligned for follow-up consultations.",
        signal: "v1 Workflow",
    },
];

const portalJourneys = [
    {
        audience: "Doctor Portal",
        title: "Manage patients and generate clinically aligned diet charts.",
        desc: "Doctors link patients by RC code, complete the Prakriti assessment, select Pathya–Apathya protocols, generate diet charts, explore herbs and recipes, manage prescriptions, and review audit logs.",
        steps: ["Patient linking", "Prakriti assessment", "Medical conditions alignment", "Diet chart generation"],
    },
    {
        audience: "Patient Portal",
        title: "Give patients access to prescribed diet documents.",
        desc: "Patients can view the diet chart and prescriptions their doctor has generated, and download PDFs of both for offline reference.",
        steps: ["Diet Chart", "Prescriptions", "Download Diet Chart PDF", "Download Prescription PDF"],
    },
];

const evidencePillars = [
    {
        title: "Evidence-first knowledge",
        desc: "Food, herb, recipe, dosha, condition, and preparation signals are treated as structured clinical knowledge rather than free-form suggestions.",
        tag: "Provenance",
    },
    {
        title: "Explainable scoring",
        desc: "Recommendations combine Prakriti, Rasa, Guna, Virya, Vipaka, condition fit, nutrient targets, and incompatibility checks.",
        tag: "Scoring",
    },
    {
        title: "Clinician-controlled output",
        desc: "Diet plans are versioned; the doctor can edit items and override warnings with a recorded rationale.",
        tag: "Review",
    },
    {
        title: "Audit-ready care",
        desc: "Prescription changes, generated plans, patient history, and clinical actions are designed to remain traceable across follow-up visits.",
        tag: "Audit",
    },
];

const safetySignals = [
    "HIPAA-aligned: audit logging live",
    "Minimum necessary access controls",
    "15-minute inactivity timeout",
    "Doctor/patient role separation",
    "Encrypted transit over HTTPS",
    "Doctor-reviewed prescriptions",
];

const footerGroups = [
    {
        title: "Product",
        links: [
            { label: "Clinical Platform", href: "#platform" },
            { label: "Care Workflow", href: "#workflow" },
            { label: "Evidence Layer", href: "#evidence" },
        ],
    },
    {
        title: "Portals",
        links: [
            { label: "Doctor Login", href: "/login" },
            { label: "Patient Access", href: "/login" },
            { label: "Create Account", href: "/register" },
        ],
    },
    {
        title: "Trust",
        links: [
            { label: `${PAPER_LABELS.dietPlanAccuracy} diet-plan accuracy (internal)`, href: "#evidence" },
            { label: "HIPAA-aligned", href: "#trust" },
            { label: "Audit Trail", href: "#trust" },
        ],
    },
];

// ── Isolated Motion Components ────────────────────────────────────────────

function CTAButton({ href, label, variant = "primary" }: { href: string; label: string; variant?: "primary" | "secondary" }) {
    return (
        <motion.div
            whileHover={{ scale: 1.02 }}
            whileTap={{ scale: 0.98, y: 1 }}
            transition={{ type: "spring", stiffness: 200, damping: 25 }}
        >
            <Link
                href={href}
                className={`inline-flex items-center gap-2 rounded-full px-7 py-3 text-[14px] font-bold transition-all ${
                    variant === "primary"
                        ? "text-white"
                        : "border border-white/22 text-white/85 hover:bg-white/8 hover:border-white/35"
                }`}
                style={
                    variant === "primary"
                        ? {
                              background: "linear-gradient(135deg, #C65A1E, #E07B39)",
                              boxShadow: "0 6px 20px rgba(198,90,30,.35)",
                          }
                        : {}
                }
            >
                {label}
                {variant === "primary" && <ArrowRight size={15} />}
            </Link>
        </motion.div>
    );
}

function ShimmerMetric({ val, label, index }: { val: string; label: string; index: number }) {
    return (
        <motion.div
            className="py-7 px-4 text-center relative"
            initial={{ opacity: 0, y: 10 }}
            whileInView={{ opacity: 1, y: 0 }}
            transition={{ delay: index * 0.08, duration: 0.4 }}
            viewport={{ once: true }}
        >
            {index > 0 && (
                <span className="absolute left-0 top-[20%] bottom-[20%] w-px" style={{ background: "rgba(255,255,255,.1)" }} aria-hidden="true"/>
            )}
            <motion.p
                className="font-serif font-bold leading-none mb-1.5"
                style={{ fontSize: "clamp(28px, 5vw, 36px)", color: "#C65A1E" }}
                animate={{ opacity: [0.7, 1, 0.7] }}
                transition={{ duration: 3, repeat: Infinity, delay: index * 0.3 }}
            >
                {val}
            </motion.p>
            <p className="text-[11.5px] font-medium" style={{ color: "rgba(245,242,236,.38)" }}>
                {label}
            </p>
        </motion.div>
    );
}

function CardVariantA({ children, delay = 0 }: { children: React.ReactNode; delay?: number }) {
    return (
        <motion.div
            className="rounded-xl p-6 transition-all duration-200 hover:-translate-y-0.5"
            style={{
                background: "rgba(255,255,255,.045)",
                border: "1px solid rgba(255,255,255,.1)",
                boxShadow: "inset 0 1px 0 rgba(255,255,255,.1)",
            }}
            initial={{ opacity: 0, y: 15 }}
            whileInView={{ opacity: 1, y: 0 }}
            transition={{ delay, type: "spring", stiffness: 100, damping: 20 }}
            viewport={{ once: true }}
            whileHover={{ boxShadow: "inset 0 1px 0 rgba(255,255,255,.2), 0 8px 16px rgba(198,90,30,.12)" }}
        >
            {children}
        </motion.div>
    );
}

function CardVariantB({ children, delay = 0 }: { children: React.ReactNode; delay?: number }) {
    return (
        <motion.div
            className="rounded-2xl p-8 transition-all duration-200 hover:-translate-y-1"
            style={{
                background: "linear-gradient(180deg, rgba(255,255,255,.055), rgba(255,255,255,.028))",
                border: "1px solid rgba(255,255,255,.1)",
                boxShadow: "inset 0 1px 0 rgba(255,255,255,.15), 0 12px 24px rgba(0,0,0,.15)",
            }}
            initial={{ opacity: 0, y: 20 }}
            whileInView={{ opacity: 1, y: 0 }}
            transition={{ delay, type: "spring", stiffness: 90, damping: 25 }}
            viewport={{ once: true }}
            whileHover={{ boxShadow: "inset 0 1px 0 rgba(255,255,255,.2), 0 16px 32px rgba(198,90,30,.15)" }}
        >
            {children}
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
            className="relative min-h-screen overflow-x-hidden text-white font-sans scroll-smooth"
            style={{ background: "#1C1A17" }}
        >
            {/* ── Subtle grid texture ─────────────────────────────────────────── */}
            <div
                className="fixed inset-0 pointer-events-none z-0"
                style={{
                    backgroundImage: "repeating-linear-gradient(90deg, transparent, transparent 80px, rgba(255,255,255,.012) 80px, rgba(255,255,255,.012) 81px)",
                }}
                aria-hidden="true"
            />

            {/* ── Background glow orbs ────────────────────────────────────────── */}
            <div className="absolute inset-0 pointer-events-none overflow-hidden z-0" aria-hidden="true">
                <div style={{
                    position: "absolute", top: -120, left: "50%", transform: "translateX(-50%)",
                    width: 700, height: 500,
                    background: "radial-gradient(ellipse, rgba(198,90,30,.12) 0%, transparent 65%)",
                }}/>
                <div style={{
                    position: "absolute", top: -60, right: -60, width: 360, height: 360,
                    background: "radial-gradient(circle, rgba(224,123,57,.08) 0%, transparent 60%)",
                }}/>
                <div style={{
                    position: "absolute", bottom: -100, left: -80, width: 400, height: 400,
                    background: "radial-gradient(circle, rgba(34,77,57,.12) 0%, transparent 60%)",
                }}/>
            </div>

            {/* ── Navbar ──────────────────────────────────────────────────────── */}
            <nav
                className="fixed inset-x-0 top-0 z-50 flex items-center justify-between px-6 sm:px-10 xl:px-16 py-4"
                style={{
                    background: "rgba(28,26,23,.88)",
                    backdropFilter: "blur(16px)",
                    WebkitBackdropFilter: "blur(16px)",
                    borderBottom: "1px solid rgba(255,255,255,.07)",
                }}
            >
                <Link href="/#top" onClick={handleHomeLogoClick} className="flex items-center gap-2.5" aria-label="RasaCare home">
                    <RasaCareLogo size="md" onDark={true} showTagline={false} />
                </Link>

                <div className="hidden xl:flex items-center gap-5 2xl:gap-6 text-[11px] font-semibold" style={{ color: "rgba(245,242,236,.48)" }}>
                    <a href="#signals" className="px-1 hover:text-white/80 transition-colors">Signals</a>
                    <a href="#capabilities" className="px-1 hover:text-white/80 transition-colors">Platform</a>
                    <a href="#workflow" className="px-1 hover:text-white/80 transition-colors">Workflow</a>
                    <a href="#trust" className="px-1 hover:text-white/80 transition-colors">Evidence</a>
                </div>

                <div className="flex items-center gap-2.5">
                    <motion.div whileHover={{ scale: 1.05 }} whileTap={{ scale: 0.95 }}>
                        <Link
                            href="/login"
                            className="rounded-full border border-white/20 px-5 py-2 text-[13px] font-medium transition-all hover:bg-white/8 hover:border-white/35"
                            style={{ color: "rgba(245,242,236,.8)" }}
                        >
                            Sign In
                        </Link>
                    </motion.div>
                    <CTAButton href="/register" label="Register" variant="primary" />
                </div>
            </nav>

            {/* ── Hero ────────────────────────────────────────────────────────── */}
            <section className="relative z-10 max-w-[1320px] mx-auto px-6 sm:px-10 xl:px-16 pt-32 pb-20">
                <motion.div className="max-w-2xl"
                    initial={{ opacity: 0 }}
                    animate={{ opacity: 1 }}
                    transition={{ duration: 0.6 }}
                >
                    <motion.div
                        className="inline-flex items-center gap-1.5 rounded-full px-4 py-[5px] mb-6 text-[11px] font-bold uppercase tracking-[0.1em]"
                        style={{
                            border: "1px solid rgba(198,90,30,.25)",
                            color: "#E07B39",
                            background: "rgba(198,90,30,.08)",
                        }}
                        initial={{ opacity: 0, y: -10 }}
                        animate={{ opacity: 1, y: 0 }}
                        transition={{ delay: 0.1, type: "spring", stiffness: 100 }}
                    >
                        Ayurvedic Clinical Intelligence
                    </motion.div>

                    <motion.h1
                        className="font-serif font-bold leading-[1.03] tracking-[-0.03em] mb-5"
                        style={{
                            fontSize: "clamp(40px, 5.5vw, 68px)",
                            color: "#F5F2EC",
                        }}
                        initial={{ opacity: 0, y: 20 }}
                        animate={{ opacity: 1, y: 0 }}
                        transition={{ delay: 0.2, type: "spring", stiffness: 80 }}
                    >
                        The Future of<br/>
                        <span style={{ color: "#C65A1E", fontStyle: "italic" }}>
                            Ayurvedic Nutrition.
                        </span>
                    </motion.h1>

                    <motion.p
                        className="text-[16px] sm:text-[17px] leading-relaxed mb-8 max-w-[520px]"
                        style={{
                            color: "rgba(245,242,236,.5)",
                        }}
                        initial={{ opacity: 0, y: 15 }}
                        animate={{ opacity: 1, y: 0 }}
                        transition={{ delay: 0.3, type: "spring", stiffness: 80 }}
                    >
                        Generate precise, Prakriti-aligned diet prescriptions. HIPAA-aligned clinical decision support for Ayurvedic practitioners.
                    </motion.p>

                    <motion.div
                        className="flex flex-wrap gap-3 mb-8"
                        initial={{ opacity: 0, y: 15 }}
                        animate={{ opacity: 1, y: 0 }}
                        transition={{ delay: 0.4, type: "spring", stiffness: 80 }}
                    >
                        <CTAButton href="/register" label="Get Started" variant="primary" />
                        <motion.div whileHover={{ scale: 1.02 }} whileTap={{ scale: 0.98 }}>
                            <Link
                                href="/login"
                                className="inline-flex items-center gap-2 rounded-full border border-white/22 px-7 py-3 text-[14px] font-semibold transition-all hover:bg-white/8 hover:border-white/35"
                                style={{ color: "rgba(245,242,236,.85)" }}
                            >
                                Practitioner Login
                            </Link>
                        </motion.div>
                    </motion.div>
                </motion.div>
            </section>

            {/* ── Stats strip ─────────────────────────────────────────────────── */}
            <div
                id="signals"
                className="relative z-10 scroll-mt-24"
                style={{ borderTop: "1px solid rgba(255,255,255,.08)", background: "rgba(0,0,0,.22)", backdropFilter: "blur(12px)" }}
            >
                <div className="max-w-[1320px] mx-auto px-6 sm:px-10 xl:px-16 pt-5 flex justify-center">
                    <motion.div
                        className="inline-flex items-center gap-2 rounded-full px-4 py-[5px] text-[10px] font-bold uppercase tracking-[0.12em]"
                        style={{ background: "rgba(198,90,30,.1)", border: "1px solid rgba(198,90,30,.22)", color: "#E07B39" }}
                        initial={{ opacity: 0 }}
                        whileInView={{ opacity: 1 }}
                        transition={{ duration: 0.4 }}
                        viewport={{ once: true }}
                    >
                        Key figures
                    </motion.div>
                </div>
                <div className="max-w-[1320px] mx-auto px-6 sm:px-10 xl:px-16 grid grid-cols-2 sm:grid-cols-4 lg:grid-cols-7">
                    <AnimatePresence>
                        {stats.map(({ val, label }, i) => (
                            <ShimmerMetric key={label} val={val} label={label} index={i} />
                        ))}
                    </AnimatePresence>
                </div>
            </div>

            {/* ── Clinical Clarity ────────────────────────────────────────────── */}
            <section id="platform" className="relative z-10 max-w-[1320px] mx-auto px-6 sm:px-10 xl:px-16 py-20 scroll-mt-24">
                <div className="grid grid-cols-1 lg:grid-cols-[0.9fr_1.25fr] gap-8 lg:gap-12 items-start">
                    <motion.div
                        initial={{ opacity: 0, x: -20 }}
                        whileInView={{ opacity: 1, x: 0 }}
                        transition={{ type: "spring", stiffness: 100 }}
                        viewport={{ once: true }}
                    >
                        <div
                            className="inline-flex items-center gap-2 rounded-full px-4 py-[5px] mb-5 text-[10px] font-bold uppercase tracking-[0.12em]"
                            style={{ background: "rgba(45,140,82,.1)", border: "1px solid rgba(45,140,82,.24)", color: "#8CD6A8" }}
                        >
                            Clinical Clarity
                        </div>
                        <h2
                            className="font-serif font-bold tracking-[-0.02em] leading-tight mb-4"
                            style={{
                                fontSize: "clamp(28px, 4vw, 42px)",
                                color: "#F5F2EC",
                            }}
                        >
                            From patient context to diet decisions.
                        </h2>
                        <p className="text-[15px] leading-relaxed max-w-lg" style={{ color: "rgba(245,242,236,.44)" }}>
                            RasaCare turns constitution, symptoms, food properties, and preparation rules into a single clinical view so practitioners can move from assessment to prescription with less guesswork.
                        </p>
                    </motion.div>

                    <motion.div
                        className="grid grid-cols-1 gap-3"
                        initial={{ opacity: 0 }}
                        whileInView={{ opacity: 1 }}
                        transition={{ staggerChildren: 0.1, delayChildren: 0.1 }}
                        viewport={{ once: true }}
                    >
                        {clarityQuestions.map(({ no, question, title, desc, tag }, idx) => (
                            <CardVariantA key={no} delay={idx * 0.1}>
                                <div className="grid grid-cols-[44px_1fr] gap-4">
                                    <div
                                        className="h-11 w-11 rounded-2xl flex items-center justify-center font-mono text-[12px] font-bold"
                                        style={{ color: "#F5F2EC", background: "rgba(198,90,30,.16)", border: "1px solid rgba(198,90,30,.24)" }}
                                    >
                                        {no}
                                    </div>
                                    <div className="min-w-0">
                                        <p className="text-[12px] font-semibold mb-1" style={{ color: "rgba(245,230,179,.72)" }}>{question}</p>
                                        <div className="flex flex-wrap items-center gap-2 mb-2">
                                            <h3 className="font-serif font-bold text-[19px]" style={{ color: "#F5F2EC" }}>{title}</h3>
                                            <span
                                                className="rounded-full px-2.5 py-0.5 text-[10px] font-bold uppercase tracking-[0.08em]"
                                                style={{ color: "#8CD6A8", background: "rgba(45,140,82,.12)", border: "1px solid rgba(45,140,82,.2)" }}
                                            >
                                                {tag}
                                            </span>
                                        </div>
                                        <p className="text-[13px] leading-relaxed" style={{ color: "rgba(245,242,236,.42)" }}>{desc}</p>
                                    </div>
                                </div>
                            </CardVariantA>
                        ))}
                    </motion.div>
                </div>
            </section>

            {/* ── Intelligence Stack ──────────────────────────────────────────── */}
            <section
                id="stack"
                className="relative z-10 py-20 scroll-mt-24"
                style={{ borderTop: "1px solid rgba(255,255,255,.07)", borderBottom: "1px solid rgba(255,255,255,.07)", background: "rgba(0,0,0,.13)" }}
            >
                <div className="max-w-[1320px] mx-auto px-6 sm:px-10 xl:px-16">
                    <motion.div
                        className="flex flex-col lg:flex-row lg:items-end justify-between gap-5 mb-12"
                        initial={{ opacity: 0, y: 20 }}
                        whileInView={{ opacity: 1, y: 0 }}
                        transition={{ type: "spring", stiffness: 100 }}
                        viewport={{ once: true }}
                    >
                        <div>
                            <div
                                className="inline-flex items-center gap-2 rounded-full px-4 py-[5px] mb-4 text-[10px] font-bold uppercase tracking-[0.12em]"
                                style={{ background: "rgba(198,90,30,.1)", border: "1px solid rgba(198,90,30,.25)", color: "#E07B39" }}
                            >
                                Intelligence Stack
                            </div>
                            <h2
                                className="font-serif font-bold tracking-[-0.02em] leading-tight"
                                style={{
                                    fontSize: "clamp(28px, 4vw, 42px)",
                                    color: "#F5F2EC",
                                }}
                            >
                                Four layers. One clinical diet workflow.
                            </h2>
                        </div>
                        <motion.div
                            className="flex flex-wrap gap-2"
                            initial={{ opacity: 0, x: 20 }}
                            whileInView={{ opacity: 1, x: 0 }}
                            transition={{ delay: 0.2 }}
                            viewport={{ once: true }}
                        >
                            {["HIPAA-aligned", "Audit-ready", "Versioned prescriptions"].map((item) => (
                                <span
                                    key={item}
                                    className="rounded-full px-3 py-1 text-[11px] font-semibold"
                                    style={{ color: "rgba(245,242,236,.72)", background: "rgba(255,255,255,.055)", border: "1px solid rgba(255,255,255,.1)" }}
                                >
                                    {item}
                                </span>
                            ))}
                        </motion.div>
                    </motion.div>

                    <motion.div
                        className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4"
                        initial={{ opacity: 0 }}
                        whileInView={{ opacity: 1 }}
                        transition={{ staggerChildren: 0.08, delayChildren: 0.1 }}
                        viewport={{ once: true }}
                    >
                        {intelligenceModules.map(({ no, title, desc, signal }, idx) => (
                            <CardVariantB key={no} delay={idx * 0.08}>
                                <div className="flex items-center justify-between gap-3 mb-5">
                                    <span className="font-mono text-[12px] font-bold" style={{ color: "rgba(198,90,30,.72)" }}>{no}</span>
                                    <span
                                        className="rounded-full px-2.5 py-0.5 text-[10px] font-bold uppercase tracking-[0.08em]"
                                        style={{ color: "#F5E6B3", background: "rgba(245,230,179,.08)", border: "1px solid rgba(245,230,179,.16)" }}
                                    >
                                        {signal}
                                    </span>
                                </div>
                                <h3 className="font-serif font-bold text-[20px] mb-2" style={{ color: "#F5F2EC" }}>{title}</h3>
                                <p className="text-[13px] leading-relaxed" style={{ color: "rgba(245,242,236,.42)" }}>{desc}</p>
                            </CardVariantB>
                        ))}
                    </motion.div>
                </div>
            </section>

            {/* ── Platform Capabilities ───────────────────────────────────────── */}
            <section id="capabilities" className="relative z-10 max-w-[1320px] mx-auto px-6 sm:px-10 xl:px-16 py-20 scroll-mt-24">
                <motion.div
                    className="text-center mb-12"
                    initial={{ opacity: 0, y: 20 }}
                    whileInView={{ opacity: 1, y: 0 }}
                    transition={{ type: "spring", stiffness: 100 }}
                    viewport={{ once: true }}
                >
                    <div
                        className="inline-flex items-center gap-2 rounded-full px-4 py-[5px] mb-4 text-[10px] font-bold uppercase tracking-[0.12em]"
                        style={{ background: "rgba(198,90,30,.1)", border: "1px solid rgba(198,90,30,.25)", color: "#E07B39" }}
                    >
                        Platform Capabilities
                    </div>
                    <h2
                        className="font-serif font-bold tracking-[-0.02em] leading-tight"
                        style={{
                            fontSize: "clamp(28px, 4vw, 42px)",
                            color: "#F5F2EC",
                        }}
                    >
                        Built for Clinical Excellence
                    </h2>
                    <p className="text-[15px] mt-3 max-w-xl mx-auto leading-relaxed" style={{ color: "rgba(245,242,236,.42)" }}>
                        Every feature is purpose-built for the Ayurvedic clinical workflow.
                    </p>
                </motion.div>

                <motion.div
                    className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4"
                    initial={{ opacity: 0 }}
                    whileInView={{ opacity: 1 }}
                    transition={{ staggerChildren: 0.06, delayChildren: 0.1 }}
                    viewport={{ once: true }}
                >
                    {features.map(({ icon: Icon, title, desc, color, bg, border }, idx) => (
                        <motion.div
                            key={title}
                            className="group rounded-2xl p-5 transition-all duration-200 hover:-translate-y-0.5"
                            style={{
                                background: "rgba(255,255,255,.045)",
                                border: `1px solid rgba(255,255,255,.1)`,
                            }}
                            onMouseEnter={(e) => { (e.currentTarget as HTMLDivElement).style.borderColor = border; }}
                            onMouseLeave={(e) => { (e.currentTarget as HTMLDivElement).style.borderColor = "rgba(255,255,255,.1)"; }}
                            initial={{ opacity: 0, y: 15 }}
                            whileInView={{ opacity: 1, y: 0 }}
                            transition={{ delay: idx * 0.06, type: "spring", stiffness: 100 }}
                            viewport={{ once: true }}
                            whileHover={{ boxShadow: "0 12px 24px rgba(198,90,30,.15)" }}
                        >
                            <div className={`mb-4 flex h-10 w-10 items-center justify-center rounded-xl ${bg} ${color}`}>
                                <Icon size={18}/>
                            </div>
                            <p className="font-serif font-semibold text-[17px] text-amber-100 mb-2 leading-snug">{title}</p>
                            <p className="text-[12.5px] leading-relaxed" style={{ color: "rgba(245,242,236,.45)" }}>{desc}</p>
                        </motion.div>
                    ))}
                </motion.div>
            </section>

            {/* ── How It Works ────────────────────────────────────────────────── */}
            <section
                id="workflow"
                className="relative z-10 py-20"
                style={{ borderTop: "1px solid rgba(255,255,255,.07)", background: "rgba(0,0,0,.15)" }}
            >
                <div className="max-w-[1320px] mx-auto px-6 sm:px-10 xl:px-16">
                    <motion.div
                        className="text-center mb-14"
                        initial={{ opacity: 0, y: 20 }}
                        whileInView={{ opacity: 1, y: 0 }}
                        transition={{ type: "spring", stiffness: 100 }}
                        viewport={{ once: true }}
                    >
                        <div
                            className="inline-flex items-center gap-2 rounded-full px-4 py-[5px] mb-4 text-[10px] font-bold uppercase tracking-[0.12em]"
                            style={{ background: "rgba(198,90,30,.1)", border: "1px solid rgba(198,90,30,.25)", color: "#E07B39" }}
                        >
                            The Process
                        </div>
                        <h2
                            className="font-serif font-bold tracking-[-0.02em]"
                            style={{
                                fontSize: "clamp(28px, 4vw, 42px)",
                                color: "#F5F2EC",
                            }}
                        >
                            How It Works
                        </h2>
                    </motion.div>

                    <motion.div
                        className="flex flex-col sm:flex-row items-start gap-0"
                        initial={{ opacity: 0 }}
                        whileInView={{ opacity: 1 }}
                        transition={{ staggerChildren: 0.15, delayChildren: 0.1 }}
                        viewport={{ once: true }}
                    >
                        {howItWorks.map(({ icon: Icon, no, title, desc }, i) => (
                            <motion.div
                                key={no}
                                className="flex sm:flex-1 flex-row sm:flex-col items-start sm:items-center gap-4 sm:gap-3 sm:text-center w-full sm:w-auto"
                                initial={{ opacity: 0, y: 15 }}
                                whileInView={{ opacity: 1, y: 0 }}
                                transition={{ delay: i * 0.15 }}
                                viewport={{ once: true }}
                            >
                                <div
                                    className="relative flex-shrink-0 w-16 h-16 rounded-2xl flex items-center justify-center transition-all group-hover:-translate-y-1"
                                    style={{ background: "rgba(198,90,30,.1)", border: "1px solid rgba(198,90,30,.22)" }}
                                >
                                    <span
                                        className="absolute -top-2 -right-2 w-5 h-5 rounded-full flex items-center justify-center font-mono text-[10px] font-bold text-white"
                                        style={{ background: "#C65A1E" }}
                                    >{i + 1}</span>
                                    <Icon size={24} style={{ color: "#C65A1E" }} strokeWidth={1.5}/>
                                </div>

                                <div className="flex-1 sm:flex-none">
                                    <p
                                        className="text-[10px] font-bold uppercase tracking-[0.1em] mb-1.5"
                                        style={{ color: "rgba(198,90,30,.65)" }}
                                    >Step {no}</p>
                                    <h3 className="font-serif font-bold text-[19px] mb-2" style={{ color: "#F5F2EC" }}>{title}</h3>
                                    <p className="text-[13px] leading-relaxed max-w-[240px] sm:mx-auto" style={{ color: "rgba(245,242,236,.42)" }}>{desc}</p>
                                </div>

                                {i < howItWorks.length - 1 && (
                                    <div
                                        className="hidden sm:block flex-shrink-0 self-start mt-8"
                                        style={{
                                            width: 52, height: 1,
                                            background: "repeating-linear-gradient(to right, rgba(198,90,30,.32) 0 5px, transparent 5px 12px)",
                                        }}
                                        aria-hidden="true"
                                    />
                                )}
                            </motion.div>
                        ))}
                    </motion.div>
                </div>
            </section>

            {/* ── Care Portals ────────────────────────────────────────────────── */}
            <section id="portals" className="relative z-10 max-w-[1320px] mx-auto px-6 sm:px-10 xl:px-16 py-20 scroll-mt-24">
                <motion.div
                    className="text-center mb-12"
                    initial={{ opacity: 0, y: 20 }}
                    whileInView={{ opacity: 1, y: 0 }}
                    transition={{ type: "spring", stiffness: 100 }}
                    viewport={{ once: true }}
                >
                    <div
                        className="inline-flex items-center gap-2 rounded-full px-4 py-[5px] mb-4 text-[10px] font-bold uppercase tracking-[0.12em]"
                        style={{ background: "rgba(198,90,30,.1)", border: "1px solid rgba(198,90,30,.25)", color: "#E07B39" }}
                    >
                        Care Portals
                    </div>
                    <h2
                        className="font-serif font-bold tracking-[-0.02em] leading-tight"
                        style={{
                            fontSize: "clamp(28px, 4vw, 42px)",
                            color: "#F5F2EC",
                        }}
                    >
                        One platform for practitioners and patients.
                    </h2>
                    <p className="text-[15px] mt-3 max-w-xl mx-auto leading-relaxed" style={{ color: "rgba(245,242,236,.42)" }}>
                        Separate workflows keep clinical authorship with doctors while giving patients a clear prescribed plan.
                    </p>
                </motion.div>
                <motion.div
                    className="grid grid-cols-1 lg:grid-cols-2 gap-5 items-stretch"
                    initial={{ opacity: 0 }}
                    whileInView={{ opacity: 1 }}
                    transition={{ staggerChildren: 0.12, delayChildren: 0.1 }}
                    viewport={{ once: true }}
                >
                    {portalJourneys.map(({ audience, title, desc, steps }, idx) => (
                        <CardVariantB key={audience} delay={idx * 0.12}>
                            <div className="flex items-center gap-3 mb-6 min-h-[32px]">
                                <span
                                    className="inline-flex items-center gap-2 rounded-full px-3 py-1 text-[10px] font-bold uppercase tracking-[0.12em] whitespace-nowrap"
                                    style={{ color: audience === "Doctor Portal" ? "#E07B39" : "#8CD6A8", background: "rgba(255,255,255,.05)", border: "1px solid rgba(255,255,255,.1)" }}
                                >
                                    {audience === "Doctor Portal" ? <Stethoscope size={12}/> : <User2 size={12}/>}
                                    {audience}
                                </span>
                            </div>
                            <h2 className="font-serif font-bold text-[28px] sm:text-[32px] leading-tight mb-3 min-h-[82px]" style={{ color: "#F5F2EC" }}>
                                {title}
                            </h2>
                            <p className="text-[14px] leading-relaxed mb-7 min-h-[78px]" style={{ color: "rgba(245,242,236,.44)" }}>{desc}</p>
                            <motion.div
                                className="mt-auto grid grid-cols-1 sm:grid-cols-2 gap-2.5"
                                initial={{ opacity: 0 }}
                                whileInView={{ opacity: 1 }}
                                transition={{ staggerChildren: 0.05, delayChildren: 0.3 }}
                                viewport={{ once: true }}
                            >
                                {steps.map((step, stepIdx) => (
                                    <motion.div
                                        key={step}
                                        className="h-[48px] rounded-xl px-3 py-2 text-[12px] font-semibold flex items-center justify-center text-center leading-snug overflow-hidden"
                                        style={{ color: "rgba(245,242,236,.68)", background: "rgba(0,0,0,.22)", border: "1px solid rgba(255,255,255,.08)" }}
                                        initial={{ opacity: 0, scale: 0.95 }}
                                        whileInView={{ opacity: 1, scale: 1 }}
                                        transition={{ delay: 0.3 + stepIdx * 0.05 }}
                                        viewport={{ once: true }}
                                    >
                                        {step}
                                    </motion.div>
                                ))}
                            </motion.div>
                        </CardVariantB>
                    ))}
                </motion.div>
            </section>

            {/* ── Evidence Layer ──────────────────────────────────────────────── */}
            <section
                id="evidence"
                className="relative z-10 py-20 scroll-mt-24"
                style={{ borderTop: "1px solid rgba(255,255,255,.07)", borderBottom: "1px solid rgba(255,255,255,.07)", background: "linear-gradient(180deg, rgba(34,77,57,.13), rgba(0,0,0,.16))" }}
            >
                <div className="max-w-[1320px] mx-auto px-6 sm:px-10 xl:px-16">
                    <div className="grid grid-cols-1 lg:grid-cols-[0.82fr_1.18fr] gap-10 lg:gap-14 items-start">
                        <motion.div
                            initial={{ opacity: 0, x: -20 }}
                            whileInView={{ opacity: 1, x: 0 }}
                            transition={{ type: "spring", stiffness: 100 }}
                            viewport={{ once: true }}
                        >
                            <div
                                className="inline-flex items-center gap-2 rounded-full px-4 py-[5px] mb-5 text-[10px] font-bold uppercase tracking-[0.12em]"
                                style={{ background: "rgba(198,90,30,.1)", border: "1px solid rgba(198,90,30,.25)", color: "#E07B39" }}
                            >
                                Evidence Layer
                            </div>
                            <h2 className="font-serif font-bold tracking-[-0.02em] leading-tight mb-4" style={{
                                fontSize: "clamp(28px, 4vw, 42px)",
                                color: "#F5F2EC",
                            }}>
                                Built around explainable Ayurvedic clinical reasoning.
                            </h2>
                            <p className="text-[15px] leading-relaxed" style={{ color: "rgba(245,242,236,.44)" }}>
                                The product is structured around diet intelligence for practitioners, grounded in Ayurvedic properties, clinical conditions, prescriptions, and patient follow-up.
                            </p>
                        </motion.div>

                        <motion.div
                            className="grid grid-cols-1 sm:grid-cols-2 gap-4 items-stretch"
                            initial={{ opacity: 0 }}
                            whileInView={{ opacity: 1 }}
                            transition={{ staggerChildren: 0.08, delayChildren: 0.1 }}
                            viewport={{ once: true }}
                        >
                            {evidencePillars.map(({ title, desc, tag }, idx) => (
                                <CardVariantB key={title} delay={idx * 0.08}>
                                    <span
                                        className="inline-flex self-start rounded-full px-2.5 py-0.5 text-[10px] font-bold uppercase tracking-[0.08em] mb-5 h-[26px] items-center"
                                        style={{ color: "#8CD6A8", background: "rgba(45,140,82,.12)", border: "1px solid rgba(45,140,82,.2)" }}
                                    >
                                        {tag}
                                    </span>
                                    <h3 className="font-serif font-bold text-[20px] leading-snug mb-3 min-h-[52px]" style={{ color: "#F5F2EC" }}>{title}</h3>
                                    <p className="text-[13px] leading-relaxed flex-1" style={{ color: "rgba(245,242,236,.42)" }}>{desc}</p>
                                </CardVariantB>
                            ))}
                        </motion.div>
                    </div>
                </div>
            </section>

            {/* ── Clinical Trust ──────────────────────────────────────────────── */}
            <section id="trust" className="relative z-10 max-w-[1320px] mx-auto px-6 sm:px-10 xl:px-16 py-20 scroll-mt-24">
                <motion.div
                    className="rounded-3xl p-6 sm:p-8 lg:p-10"
                    style={{ background: "linear-gradient(135deg, rgba(198,90,30,.12), rgba(45,140,82,.1))", border: "1px solid rgba(255,255,255,.1)" }}
                    initial={{ opacity: 0, y: 20 }}
                    whileInView={{ opacity: 1, y: 0 }}
                    transition={{ type: "spring", stiffness: 100 }}
                    viewport={{ once: true }}
                >
                    <div className="grid grid-cols-1 lg:grid-cols-[0.92fr_1.08fr] gap-8 lg:gap-12 items-center">
                        <motion.div
                            initial={{ opacity: 0, x: -20 }}
                            whileInView={{ opacity: 1, x: 0 }}
                            transition={{ delay: 0.1, type: "spring", stiffness: 100 }}
                            viewport={{ once: true }}
                        >
                            <div
                                className="inline-flex items-center gap-2 rounded-full px-4 py-[5px] mb-5 text-[10px] font-bold uppercase tracking-[0.12em]"
                                style={{ background: "rgba(255,255,255,.06)", border: "1px solid rgba(255,255,255,.1)", color: "#F5E6B3" }}
                            >
                                Clinical Trust
                            </div>
                            <h2 className="font-serif font-bold tracking-[-0.02em] mb-4" style={{
                                fontSize: "clamp(28px, 4vw, 44px)",
                                lineHeight: 1.2,
                                color: "#F5F2EC",
                            }}>
                                A safer posture for practitioner-led nutrition.
                            </h2>
                            <p className="text-[15px] leading-relaxed" style={{ color: "rgba(245,242,236,.46)" }}>
                                RasaCare is positioned as clinical decision support with HIPAA-aligned controls including live audit logging, role-based doctor/patient access, minimum necessary access, 15-minute inactivity timeout, and encrypted transit.
                            </p>
                        </motion.div>

                        <motion.div
                            className="grid grid-cols-1 sm:grid-cols-2 gap-3"
                            initial={{ opacity: 0 }}
                            whileInView={{ opacity: 1 }}
                            transition={{ staggerChildren: 0.06, delayChildren: 0.15 }}
                            viewport={{ once: true }}
                        >
                            {safetySignals.map((signal, idx) => (
                                <motion.div
                                    key={signal}
                                    className="flex items-center gap-3 rounded-2xl p-4"
                                    style={{ background: "rgba(0,0,0,.2)", border: "1px solid rgba(255,255,255,.08)" }}
                                    initial={{ opacity: 0, x: -10 }}
                                    whileInView={{ opacity: 1, x: 0 }}
                                    transition={{ delay: 0.15 + idx * 0.06 }}
                                    viewport={{ once: true }}
                                >
                                    <motion.span
                                        className="h-2 w-2 rounded-full flex-shrink-0"
                                        style={{ background: "#8CD6A8", boxShadow: "0 0 12px rgba(140,214,168,.75)" }}
                                        animate={{ scale: [1, 1.3, 1] }}
                                        transition={{ duration: 2, repeat: Infinity, delay: idx * 0.2 }}
                                        aria-hidden="true"
                                    />
                                    <span className="text-[13px] font-semibold" style={{ color: "rgba(245,242,236,.7)" }}>{signal}</span>
                                </motion.div>
                            ))}
                        </motion.div>
                    </div>
                </motion.div>
            </section>

            {/* ── Final CTA ───────────────────────────────────────────────────── */}
            <section className="relative z-10 max-w-[1320px] mx-auto px-6 sm:px-10 xl:px-16 pb-20">
                <motion.div
                    className="rounded-3xl px-6 py-8 sm:px-10 sm:py-10 flex flex-col lg:flex-row lg:items-center justify-between gap-6"
                    style={{ background: "rgba(0,0,0,.24)", border: "1px solid rgba(255,255,255,.09)" }}
                    initial={{ opacity: 0, y: 20 }}
                    whileInView={{ opacity: 1, y: 0 }}
                    transition={{ type: "spring", stiffness: 100 }}
                    viewport={{ once: true }}
                >
                    <motion.div
                        initial={{ opacity: 0, x: -20 }}
                        whileInView={{ opacity: 1, x: 0 }}
                        transition={{ delay: 0.1 }}
                        viewport={{ once: true }}
                    >
                        <div
                            className="inline-flex items-center gap-2 rounded-full px-4 py-[5px] mb-4 text-[10px] font-bold uppercase tracking-[0.12em]"
                            style={{ background: "rgba(198,90,30,.1)", border: "1px solid rgba(198,90,30,.25)", color: "#E07B39" }}
                        >
                            Start with the first clinical version
                        </div>
                        <h2 className="font-serif font-bold leading-tight" style={{
                            fontSize: "clamp(24px, 3vw, 38px)",
                            color: "#F5F2EC",
                        }}>
                            Generate, review, and prescribe Ayurvedic diet plans with RasaCare.
                        </h2>
                    </motion.div>
                    <motion.div
                        className="flex flex-wrap gap-3 flex-shrink-0"
                        initial={{ opacity: 0, x: 20 }}
                        whileInView={{ opacity: 1, x: 0 }}
                        transition={{ delay: 0.15 }}
                        viewport={{ once: true }}
                    >
                        <CTAButton href="/register" label="Create Account" variant="primary" />
                        <motion.div whileHover={{ scale: 1.02 }} whileTap={{ scale: 0.98 }}>
                            <Link
                                href="/login"
                                className="inline-flex items-center gap-2 rounded-full border border-white/18 px-7 py-3 text-[14px] font-semibold transition-all hover:bg-white/8"
                                style={{ color: "rgba(245,242,236,.82)" }}
                            >
                                Sign In
                            </Link>
                        </motion.div>
                    </motion.div>
                </motion.div>
            </section>

            {/* ── Footer ──────────────────────────────────────────────────────── */}
            <footer
                className="relative z-10 py-10"
                style={{ borderTop: "1px solid rgba(255,255,255,.07)", background: "rgba(0,0,0,.18)" }}
            >
                <div className="max-w-[1320px] mx-auto px-6 sm:px-10 xl:px-16">
                    <div className="grid grid-cols-1 lg:grid-cols-[1.25fr_1fr_1fr_1fr] gap-8 pb-8">
                        <motion.div
                            initial={{ opacity: 0, y: 20 }}
                            whileInView={{ opacity: 1, y: 0 }}
                            transition={{ type: "spring", stiffness: 100 }}
                            viewport={{ once: true }}
                        >
                            <RasaCareLogo size="sm" onDark={true} showTagline={false} />
                            <p className="text-[13px] leading-relaxed mt-4 max-w-sm" style={{ color: "rgba(245,242,236,.42)" }}>
                                Doctor-prescribable Ayurvedic clinical diet intelligence for Prakriti-aware nutrition, condition-sensitive plans, and patient follow-up.
                            </p>
                            <div className="flex flex-wrap gap-2 mt-5">
                                {[`${PAPER_LABELS.dietPlanAccuracy} diet-plan accuracy (internal)`, "HIPAA-aligned", "v1"].map((item) => (
                                    <span
                                        key={item}
                                        className="rounded-full px-2.5 py-1 text-[10px] font-bold uppercase tracking-[0.08em]"
                                        style={{ color: "#F5E6B3", background: "rgba(245,230,179,.08)", border: "1px solid rgba(245,230,179,.14)" }}
                                    >
                                        {item}
                                    </span>
                                ))}
                            </div>
                        </motion.div>

                        {footerGroups.map(({ title, links }, groupIdx) => (
                            <motion.div
                                key={title}
                                initial={{ opacity: 0, y: 20 }}
                                whileInView={{ opacity: 1, y: 0 }}
                                transition={{ delay: (groupIdx + 1) * 0.08, type: "spring", stiffness: 100 }}
                                viewport={{ once: true }}
                            >
                                <h3 className="text-[11px] font-bold uppercase tracking-[0.14em] mb-4" style={{ color: "rgba(245,242,236,.58)" }}>
                                    {title}
                                </h3>
                                <div className="flex flex-col gap-2.5">
                                    {links.map(({ label, href }) => (
                                        <Link
                                            key={label}
                                            href={href}
                                            className="text-[13px] transition-colors hover:text-white/75"
                                            style={{ color: "rgba(245,242,236,.36)" }}
                                        >
                                            {label}
                                        </Link>
                                    ))}
                                </div>
                            </motion.div>
                        ))}
                    </div>

                    <motion.div
                        className="flex flex-col md:flex-row md:items-center justify-between gap-3 pt-6"
                        style={{ borderTop: "1px solid rgba(255,255,255,.07)" }}
                        initial={{ opacity: 0 }}
                        whileInView={{ opacity: 1 }}
                        transition={{ delay: 0.4 }}
                        viewport={{ once: true }}
                    >
                        <p className="text-[11px] leading-relaxed max-w-3xl" style={{ color: "rgba(245,242,236,.28)" }}>
                            RasaCare supports clinical decision-making and does not replace practitioner judgment. Diet plans should be reviewed by a qualified Ayurvedic practitioner before use.
                        </p>
                        <div className="flex items-center gap-3 flex-shrink-0">
                            <span className="text-[11px]" style={{ color: "rgba(245,242,236,.3)" }}>© 2025 RasaCare</span>
                            <span
                                className="font-mono text-[10px] px-2.5 py-0.5 rounded-full"
                                style={{ background: "rgba(255,255,255,.06)", border: "1px solid rgba(255,255,255,.08)", color: "rgba(245,242,236,.38)" }}
                            >v1.0</span>
                        </div>
                    </motion.div>
                </div>
            </footer>
        </main>
    );
}
