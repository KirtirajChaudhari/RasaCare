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
            { label: `${PAPER_LABELS.dietPlanAccuracy} diet-plan accuracy`, href: "#signals" },
            { label: "HIPAA-compliant", href: "#signals" },
            { label: "Clinical Support", href: "#signals" },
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

                <div className="flex items-center gap-2.5">
                    <Link
                        href="/login"
                        className="rounded-full border border-white/20 px-5 py-2 text-[13px] font-medium transition-all hover:bg-white/8 hover:border-white/35"
                        style={{ color: "rgba(245,242,236,.8)" }}
                    >
                        Sign In
                    </Link>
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
                        className="font-serif font-bold leading-[1.03] tracking-[-0.03em] mb-2"
                        style={{
                            fontSize: "clamp(40px, 5.5vw, 68px)",
                            color: "#F5F2EC",
                        }}
                        initial={{ opacity: 0, y: 20 }}
                        animate={{ opacity: 1, y: 0 }}
                        transition={{ delay: 0.2, type: "spring", stiffness: 80 }}
                    >
                        Ranked diet prescriptions<br/>
                        <span style={{ color: "#C65A1E", fontStyle: "italic" }}>
                            in seconds.
                        </span>
                    </motion.h1>

                    <motion.p
                        className="text-[14px] font-medium mb-5"
                        style={{ color: "#8CD6A8" }}
                        initial={{ opacity: 0, y: 15 }}
                        animate={{ opacity: 1, y: 0 }}
                        transition={{ delay: 0.25, type: "spring", stiffness: 80 }}
                    >
                        Ayurvedic diet intelligence for practitioners
                    </motion.p>

                    <motion.p
                        className="text-[16px] sm:text-[17px] leading-relaxed mb-8 max-w-[520px]"
                        style={{
                            color: "rgba(245,242,236,.5)",
                        }}
                        initial={{ opacity: 0, y: 15 }}
                        animate={{ opacity: 1, y: 0 }}
                        transition={{ delay: 0.3, type: "spring", stiffness: 80 }}
                    >
                        Clinical decision support for Prakriti-aligned nutrition. HIPAA-compliant prescriptions and patient tracking.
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
                    {features.map(({ icon: Icon, title, desc }, idx) => (
                        <motion.div
                            key={title}
                            className="group rounded-2xl p-5 transition-all duration-200 hover:-translate-y-0.5"
                            style={{
                                background: "rgba(255,255,255,.045)",
                                border: `1px solid rgba(255,255,255,.1)`,
                            }}
                            initial={{ opacity: 0, y: 15 }}
                            whileInView={{ opacity: 1, y: 0 }}
                            transition={{ delay: idx * 0.06, type: "spring", stiffness: 100 }}
                            viewport={{ once: true }}
                            whileHover={{ boxShadow: "0 12px 24px rgba(198,90,30,.15)" }}
                        >
                            <div className="mb-4 flex h-10 w-10 items-center justify-center rounded-xl" style={{ background: "rgba(198,90,30,.1)" }}>
                                <Icon size={18} style={{ color: "#C65A1E" }}/>
                            </div>
                            <p className="font-serif font-semibold text-[17px] mb-2 leading-snug" style={{ color: "#F5F2EC" }}>{title}</p>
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
