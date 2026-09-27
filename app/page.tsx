"use client";

import { useEffect, useState, type MouseEvent } from "react";
import Link from "next/link";
import { ArrowRight, Leaf, ShieldCheck, FlaskConical, BookOpenText, Stethoscope, User2, Database, Activity } from "lucide-react";
import { RasaCareLogo } from "@/components/shared/RasaCareLogo";
import { PAPER_LABELS, liveCount } from "@/lib/paperFacts";
import { api } from "@/lib/api";

// ── Triskelion — three dosha arcs ──────────────────────────────────────────
function Triskelion({ size = 14 }: { size?: number }) {
    return (
        <svg width={size} height={size} viewBox="0 0 64 64" fill="none" strokeLinecap="round">
            <g transform="translate(32 32)">
                <path d="M 0 -20 A 20 20 0 0 1 17.3 10" stroke="#3B9BD4" fill="none" strokeWidth="3"/>
                <circle cx="0" cy="-20" r="5" fill="#3B9BD4"/>
                <path d="M 17.3 10 A 20 20 0 0 1 -17.3 10" stroke="#E05A25" fill="none" strokeWidth="3"/>
                <circle cx="17.3" cy="10" r="5" fill="#E05A25"/>
                <path d="M -17.3 10 A 20 20 0 0 1 0 -20" stroke="#2D8C52" fill="none" strokeWidth="3"/>
                <circle cx="-17.3" cy="10" r="5" fill="#2D8C52"/>
                <circle cx="0" cy="0" r="5" fill="rgba(255,255,255,.15)" stroke="rgba(255,255,255,.25)" strokeWidth="1.5"/>
            </g>
        </svg>
    );
}

// ── Lotus eight-petal SVG ──────────────────────────────────────────────────
function LotusOrbit({ size = 30, opacity = 0.72 }: { size?: number; opacity?: number }) {
    return (
        <svg width={size} height={size} viewBox="0 0 64 64" fill="none"
            stroke="rgba(198,90,30,.6)" strokeWidth="1.5"
            strokeLinecap="round" strokeLinejoin="round" opacity={opacity}>
            <circle cx="32" cy="32" r="3" fill="rgba(198,90,30,.6)"/>
            <path d="M32 32 C 32 18, 22 12, 18 16 C 14 20, 18 28, 32 32 Z"/>
            <path d="M32 32 C 32 18, 42 12, 46 16 C 50 20, 46 28, 32 32 Z"/>
            <path d="M32 32 C 46 32, 52 22, 48 18 C 44 14, 36 18, 32 32 Z"/>
            <path d="M32 32 C 46 32, 52 42, 48 46 C 44 50, 36 46, 32 32 Z"/>
            <path d="M32 32 C 32 46, 42 52, 46 48 C 50 44, 46 36, 32 32 Z"/>
            <path d="M32 32 C 32 46, 22 52, 18 48 C 14 44, 18 36, 32 32 Z"/>
            <path d="M32 32 C 18 32, 12 42, 16 46 C 20 50, 28 46, 32 32 Z"/>
            <path d="M32 32 C 18 32, 12 22, 16 18 C 20 14, 28 18, 32 32 Z"/>
        </svg>
    );
}

// ── Animated mandala hero visual ───────────────────────────────────────────
function HeroVisual() {
    const doshaPoints = [
        { angle: -90, color: "#3B9BD4", label: "Vata",  glow: "rgba(59,155,212,.8)"  },
        { angle:  30, color: "#E05A25", label: "Pitta", glow: "rgba(224,90,37,.8)"   },
        { angle: 150, color: "#2D8C52", label: "Kapha", glow: "rgba(45,140,82,.8)"   },
    ];
    const rasaPetals = [
        { angle: 0, fill: "#F5E6B3" }, { angle: 60,  fill: "#DDE8B8" },
        { angle: 120, fill: "#C9D9E8" }, { angle: 180, fill: "#F0C8C0" },
        { angle: 240, fill: "#D9C8E0" }, { angle: 300, fill: "#D9C8B0" },
    ];

    return (
        <div
            className="relative flex-shrink-0 hidden lg:block"
            style={{ width: 420, height: 420 }}
            aria-hidden="true"
        >
            {/* Orbit ring 1 — saffron solid, glowing dots — top/left = (420-400)/2 */}
            <div style={{
                position: "absolute", width: 400, height: 400, top: 10, left: 10, borderRadius: "50%",
                border: "1px solid rgba(198,90,30,.15)",
                animation: "heroOrbit 30s linear infinite",
            }}>
                <span style={{
                    position: "absolute", width: 7, height: 7, borderRadius: "50%",
                    background: "#C65A1E", boxShadow: "0 0 10px rgba(198,90,30,.9)",
                    top: -3.5, left: "50%", marginLeft: -3.5,
                }}/>
                <span style={{
                    position: "absolute", width: 7, height: 7, borderRadius: "50%",
                    background: "#E07B39", boxShadow: "0 0 10px rgba(224,123,57,.9)",
                    bottom: -3.5, left: "50%", marginLeft: -3.5,
                }}/>
            </div>

            {/* Orbit ring 2 — dashed white, counter-rotating — top/left = (420-310)/2 */}
            <div style={{
                position: "absolute", width: 310, height: 310, top: 55, left: 55, borderRadius: "50%",
                border: "1px dashed rgba(255,255,255,.06)",
                animation: "heroOrbitRv 20s linear infinite",
            }}>
                <span style={{
                    position: "absolute", width: 5, height: 5, borderRadius: "50%",
                    background: "rgba(255,255,255,.3)", boxShadow: "0 0 6px rgba(255,255,255,.4)",
                    top: -2.5, left: "50%", marginLeft: -2.5,
                }}/>
            </div>

            {/* Orbit ring 3 — faint saffron — top/left = (420-220)/2 */}
            <div style={{
                position: "absolute", width: 220, height: 220, top: 100, left: 100, borderRadius: "50%",
                border: "1px solid rgba(198,90,30,.07)",
                animation: "heroOrbit 44s linear infinite",
            }}/>

            {/* Dosha constellation dots on outer orbit */}
            {doshaPoints.map(({ angle, color, label, glow }) => {
                const r = 155;
                const rad = (angle * Math.PI) / 180;
                const x = 210 + r * Math.cos(rad);
                const y = 210 + r * Math.sin(rad);
                return (
                    <div key={label} style={{
                        position: "absolute", left: x, top: y,
                        transform: "translate(-50%, -50%)",
                        display: "flex", flexDirection: "column", alignItems: "center", gap: 5,
                    }}>
                        <div style={{
                            width: 13, height: 13, borderRadius: "50%", background: color,
                            boxShadow: `0 0 16px ${glow}, 0 0 32px ${glow.replace(".8", ".3")}`,
                        }}/>
                        <span style={{
                            fontFamily: "'Playfair Display', serif", fontStyle: "italic",
                            fontSize: 12, color: "rgba(255,255,255,.5)", letterSpacing: ".03em",
                        }}>{label}</span>
                    </div>
                );
            })}

            {/* Rasa petals — six ellipses counter-rotating on inner ring — top/left = (420-220)/2 */}
            <div style={{
                position: "absolute", width: 220, height: 220, top: 100, left: 100,
                animation: "heroOrbitRv 62s linear infinite",
            }}>
                {rasaPetals.map(({ angle, fill }) => {
                    const r = 95;
                    const rad = (angle * Math.PI) / 180;
                    const x = 110 + r * Math.cos(rad);
                    const y = 110 + r * Math.sin(rad);
                    return (
                        <div key={angle} style={{
                            position: "absolute", left: x, top: y,
                            width: 17, height: 34,
                            borderRadius: "50% 50% 50% 50% / 30% 30% 70% 70%",
                            background: fill, opacity: .6,
                            transform: `translate(-50%, -50%) rotate(${angle}deg)`,
                        }}/>
                    );
                })}
            </div>

            {/* Center — pulse ring + concentric spinner + lotus — absolutely centered (88px cluster) */}
            <div style={{ position: "absolute", left: 166, top: 166, zIndex: 10 }}>
                {/* Pulse ring */}
                <div style={{
                    width: 88, height: 88, borderRadius: "50%",
                    border: "1.5px solid rgba(198,90,30,.3)",
                    display: "flex", alignItems: "center", justifyContent: "center",
                    position: "relative",
                    animation: "heroPulse 2.8s ease-in-out infinite",
                }}>
                    {/* Tri-arc spinner container */}
                    <div style={{ width: 58, height: 58, position: "relative", flexShrink: 0 }}>
                        <div style={{
                            position: "absolute", inset: 0, border: "2.5px solid transparent",
                            borderTopColor: "#3B9BD4", borderRadius: "50%",
                            animation: "heroSpin 1.4s linear infinite",
                        }}/>
                        <div style={{
                            position: "absolute", inset: 6, border: "2.5px solid transparent",
                            borderTopColor: "#E05A25", borderRadius: "50%",
                            animation: "heroSpin 1.4s linear infinite",
                            animationDelay: "-.47s",
                        }}/>
                        <div style={{
                            position: "absolute", inset: 12, border: "2.5px solid transparent",
                            borderTopColor: "#2D8C52", borderRadius: "50%",
                            animation: "heroSpin 1.4s linear infinite",
                            animationDelay: "-.93s",
                        }}/>
                    </div>
                    {/* Lotus — outer div centers, inner div animates (avoids transform conflict) */}
                    <div style={{
                        position: "absolute", top: "50%", left: "50%",
                        transform: "translate(-50%, -50%)",
                        display: "flex", alignItems: "center", justifyContent: "center",
                        pointerEvents: "none",
                    }}>
                        <div style={{ animation: "heroFloat 5s ease-in-out infinite" }}>
                            <LotusOrbit size={30} opacity={0.75}/>
                        </div>
                    </div>
                </div>
            </div>
        </div>
    );
}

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

// Paper figures come from paperFacts; herb and recipe counts are live from GET /stats/counts.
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
            {/* ── Subtle vertical grid texture ─────────────────────────────── */}
            <div
                className="fixed inset-0 pointer-events-none z-0"
                style={{
                    backgroundImage: "repeating-linear-gradient(90deg, transparent, transparent 80px, rgba(255,255,255,.012) 80px, rgba(255,255,255,.012) 81px)",
                }}
                aria-hidden="true"
            />

            {/* ── Background glow orbs ─────────────────────────────────────── */}
            <div className="absolute inset-0 pointer-events-none overflow-hidden z-0" aria-hidden="true">
                {/* Saffron top-center */}
                <div style={{
                    position: "absolute", top: -120, left: "50%", transform: "translateX(-50%)",
                    width: 700, height: 500,
                    background: "radial-gradient(ellipse, rgba(198,90,30,.18) 0%, transparent 65%)",
                }}/>
                {/* Gold top-right */}
                <div style={{
                    position: "absolute", top: -60, right: -60, width: 360, height: 360,
                    background: "radial-gradient(circle, rgba(224,123,57,.12) 0%, transparent 60%)",
                }}/>
                {/* Forest bottom-left */}
                <div style={{
                    position: "absolute", bottom: -100, left: -80, width: 400, height: 400,
                    background: "radial-gradient(circle, rgba(34,77,57,.18) 0%, transparent 60%)",
                }}/>
            </div>

            {/* ── Navbar ───────────────────────────────────────────────────── */}
            <nav
                className="fixed inset-x-0 top-0 z-50 flex items-center justify-between px-6 sm:px-10 xl:px-16 py-4"
                style={{
                    background: "rgba(28,26,23,.88)",
                    backdropFilter: "blur(16px)",
                    WebkitBackdropFilter: "blur(16px)",
                    borderBottom: "1px solid rgba(255,255,255,.07)",
                }}
            >
                {/* Logo */}
                <Link href="/#top" onClick={handleHomeLogoClick} className="flex items-center gap-2.5" aria-label="RasaCare home">
                    <RasaCareLogo size="md" onDark={true} showTagline={false} />
                </Link>

                <div className="hidden xl:flex items-center gap-5 2xl:gap-6 text-[11px] font-semibold" style={{ color: "rgba(245,242,236,.48)" }}>
                    <a href="#signals" className="px-1 hover:text-white/80 transition-colors">Signals</a>
                    <a href="#platform" className="px-1 hover:text-white/80 transition-colors">Platform</a>
                    <a href="#stack" className="px-1 hover:text-white/80 transition-colors">Stack</a>
                    <a href="#capabilities" className="px-1 hover:text-white/80 transition-colors">Capabilities</a>
                    <a href="#workflow" className="px-1 hover:text-white/80 transition-colors">Process</a>
                    <a href="#portals" className="px-1 hover:text-white/80 transition-colors">Portals</a>
                    <a href="#evidence" className="px-1 hover:text-white/80 transition-colors">Evidence</a>
                    <a href="#trust" className="px-1 hover:text-white/80 transition-colors">Trust</a>
                </div>

                {/* Nav actions */}
                <div className="flex items-center gap-2">
                    <Link
                        href="/login"
                        className="rounded-full border border-white/20 px-3 sm:px-5 py-2 text-[12px] sm:text-[13px] font-medium transition-all hover:bg-white/8 hover:border-white/35"
                        style={{ color: "rgba(245,242,236,.8)" }}
                    >
                        Sign In
                    </Link>
                    <Link
                        href="/register"
                        className="rounded-full px-3 sm:px-5 py-2 text-[12px] sm:text-[13px] font-bold text-white transition-all hover:-translate-y-px"
                        style={{
                            background: "linear-gradient(135deg, #C65A1E, #E07B39)",
                            boxShadow: "0 4px 14px rgba(198,90,30,.35)",
                        }}
                    >
                        Register
                    </Link>
                </div>
            </nav>

            {/* ── Hero ─────────────────────────────────────────────────────── */}
            <section className="relative z-10 max-w-[1320px] mx-auto px-6 sm:px-10 xl:px-16 pt-28 sm:pt-32 pb-16 sm:pb-20 flex flex-col lg:flex-row items-center gap-10 lg:gap-16">

                {/* Left: copy */}
                <div className="flex-1 min-w-0">
                    {/* Eyebrow shimmer badge */}
                    <div
                        className="inline-flex items-center gap-2 rounded-full px-4 py-[5px] mb-6 text-[11px] font-bold uppercase tracking-[0.1em]"
                        style={{
                            border: "1px solid rgba(198,90,30,.3)",
                            color: "#E07B39",
                            background: "linear-gradient(90deg, rgba(198,90,30,.12) 0%, rgba(224,123,57,.22) 50%, rgba(198,90,30,.12) 100%)",
                            backgroundSize: "200% 100%",
                            animation: "heroShimmer 3s linear infinite",
                        }}
                    >
                        <Triskelion size={13}/>
                        Ayurvedic Clinical Intelligence
                    </div>

                    {/* Headline */}
                    <h1
                        className="font-serif font-bold leading-[1.03] tracking-[-0.03em] mb-5"
                        style={{
                            fontSize: "clamp(40px, 5.5vw, 68px)",
                            color: "#F5F2EC",
                            animation: "heroFadeUp .55s .06s ease both",
                        }}
                    >
                        The Future of<br/>
                        <span style={{ color: "#C65A1E", fontStyle: "italic" }}>
                            Ayurvedic Nutrition.
                        </span>
                    </h1>

                    {/* Sub-headline */}
                    <p
                        className="text-[16px] sm:text-[17px] leading-relaxed mb-8 max-w-[520px]"
                        style={{
                            color: "rgba(245,242,236,.5)",
                            animation: "heroFadeUp .55s .14s ease both",
                        }}
                    >
                        RasaCare fuses classical Ayurvedic wisdom with modern AI — empowering practitioners with a HIPAA-aligned diet generation engine ({PAPER_LABELS.dietPlanAccuracyLong}) for precise,{" "}
                        <em className="font-serif not-italic" style={{ color: "rgba(198,90,30,.85)", fontStyle: "italic" }}>
                            Prakriti
                        </em>
                        -aligned diet prescriptions.
                    </p>

                    {/* CTA row */}
                    <div
                        className="flex flex-wrap gap-3 mb-8"
                        style={{ animation: "heroFadeUp .55s .22s ease both" }}
                    >
                        <Link
                            href="/register"
                            className="inline-flex items-center gap-2 rounded-full px-7 py-3 text-[14px] font-bold text-white transition-all hover:-translate-y-px"
                            style={{
                                background: "linear-gradient(135deg, #C65A1E, #E07B39)",
                                boxShadow: "0 6px 20px rgba(198,90,30,.35)",
                            }}
                        >
                            Get Started <ArrowRight size={15}/>
                        </Link>
                        <Link
                            href="/login"
                            className="inline-flex items-center gap-2 rounded-full border border-white/22 px-7 py-3 text-[14px] font-semibold transition-all hover:bg-white/8 hover:border-white/35"
                            style={{ color: "rgba(245,242,236,.85)" }}
                        >
                            Practitioner Login
                        </Link>
                    </div>

                    {/* Role chips */}
                    <div
                        className="flex flex-wrap gap-2.5"
                        style={{ animation: "heroFadeUp .55s .30s ease both" }}
                    >
                        {[
                            { Icon: Stethoscope, label: "For Doctors",  color: "#E05A25", bg: "rgba(224,90,37,.12)",  border: "rgba(224,90,37,.28)"  },
                            { Icon: User2,       label: "For Patients", color: "#2D8C52", bg: "rgba(45,140,82,.12)", border: "rgba(45,140,82,.28)"  },
                        ].map(({ Icon, label, color, bg, border }) => (
                            <span
                                key={label}
                                className="inline-flex items-center gap-1.5 rounded-full px-3 py-[5px] text-[12px] font-semibold"
                                style={{ color, background: bg, border: `1px solid ${border}` }}
                            >
                                <Icon size={12}/>{label}
                            </span>
                        ))}
                        <span
                            className="inline-flex items-center gap-1.5 rounded-full px-3.5 py-[5px] text-[11px] font-bold"
                            style={{
                                color: "#FFF7ED",
                                background: "linear-gradient(135deg, rgba(198,90,30,.92), rgba(45,140,82,.72))",
                                border: "1px solid rgba(255,230,190,.34)",
                                boxShadow: "0 8px 24px rgba(198,90,30,.22)",
                            }}
                        >
                            {PAPER_LABELS.dietPlanAccuracy} diet-plan accuracy (internal eval)
                        </span>
                        <span
                            className="inline-flex items-center gap-1.5 rounded-full px-3 py-[5px] text-[11px] font-mono uppercase"
                            style={{
                                color: "#F5E6B3",
                                background: "linear-gradient(135deg, rgba(245,230,179,.12), rgba(198,90,30,.16))",
                                border: "1px solid rgba(245,230,179,.24)",
                                boxShadow: "inset 0 0 18px rgba(245,230,179,.06)",
                            }}
                        >
                            <span
                                className="h-1.5 w-1.5 rounded-full"
                                style={{ background: "#F5E6B3", boxShadow: "0 0 10px rgba(245,230,179,.85)" }}
                                aria-hidden="true"
                            />
                            v1
                        </span>
                    </div>
                </div>

                {/* Right: animated mandala (desktop only) */}
                <HeroVisual />
            </section>

            {/* ── Stats strip ──────────────────────────────────────────────── */}
            <div
                id="signals"
                className="relative z-10 scroll-mt-24"
                style={{ borderTop: "1px solid rgba(255,255,255,.08)", background: "rgba(0,0,0,.22)", backdropFilter: "blur(12px)" }}
            >
                <div className="max-w-[1320px] mx-auto px-6 sm:px-10 xl:px-16 pt-5 flex justify-center">
                    <div
                        className="inline-flex items-center gap-2 rounded-full px-4 py-[5px] text-[10px] font-bold uppercase tracking-[0.12em]"
                        style={{ background: "rgba(198,90,30,.1)", border: "1px solid rgba(198,90,30,.22)", color: "#E07B39" }}
                    >
                        <Triskelion size={12}/>
                        Key figures
                    </div>
                </div>
                <div className="max-w-[1320px] mx-auto px-6 sm:px-10 xl:px-16 grid grid-cols-2 sm:grid-cols-4 lg:grid-cols-7">
                    {stats.map(({ val, label }, i) => (
                        <div
                            key={label}
                            className="py-7 px-4 text-center relative"
                        >
                            {i > 0 && (
                                <span className="absolute left-0 top-[20%] bottom-[20%] w-px" style={{ background: "rgba(255,255,255,.1)" }} aria-hidden="true"/>
                            )}
                            <p className="font-serif font-bold text-[32px] sm:text-[36px] leading-none mb-1.5" style={{ color: "#C65A1E" }}>{val}</p>
                            <p className="text-[11.5px] font-medium" style={{ color: "rgba(245,242,236,.38)" }}>{label}</p>
                        </div>
                    ))}
                </div>
            </div>

            {/* ── Feature cards ─────────────────────────────────────────────── */}
            <section id="platform" className="relative z-10 max-w-[1320px] mx-auto px-6 sm:px-10 xl:px-16 py-20 scroll-mt-24">
                <div className="grid grid-cols-1 lg:grid-cols-[0.9fr_1.25fr] gap-8 lg:gap-12 items-start">
                    <div>
                        <div
                            className="inline-flex items-center gap-2 rounded-full px-4 py-[5px] mb-5 text-[10px] font-bold uppercase tracking-[0.12em]"
                            style={{ background: "rgba(45,140,82,.1)", border: "1px solid rgba(45,140,82,.24)", color: "#8CD6A8" }}
                        >
                            <Triskelion size={12}/>
                            Clinical Clarity
                        </div>
                        <h2
                            className="font-serif font-bold text-[34px] sm:text-[42px] tracking-[-0.02em] leading-tight mb-4"
                            style={{ color: "#F5F2EC" }}
                        >
                            From patient context to diet decisions.
                        </h2>
                        <p className="text-[15px] leading-relaxed max-w-lg" style={{ color: "rgba(245,242,236,.44)" }}>
                            RasaCare turns constitution, symptoms, food properties, and preparation rules into a single clinical view so practitioners can move from assessment to prescription with less guesswork.
                        </p>
                    </div>

                    <div className="grid grid-cols-1 gap-3">
                        {clarityQuestions.map(({ no, question, title, desc, tag }) => (
                            <div
                                key={no}
                                className="group grid grid-cols-[44px_1fr] gap-4 rounded-2xl p-5 transition-all duration-200 hover:-translate-y-0.5"
                                style={{ background: "rgba(255,255,255,.045)", border: "1px solid rgba(255,255,255,.1)" }}
                            >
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
                        ))}
                    </div>
                </div>
            </section>

            <section
                id="stack"
                className="relative z-10 py-20 scroll-mt-24"
                style={{ borderTop: "1px solid rgba(255,255,255,.07)", borderBottom: "1px solid rgba(255,255,255,.07)", background: "rgba(0,0,0,.13)" }}
            >
                <div className="max-w-[1320px] mx-auto px-6 sm:px-10 xl:px-16">
                    <div className="flex flex-col lg:flex-row lg:items-end justify-between gap-5 mb-12">
                        <div>
                            <div
                                className="inline-flex items-center gap-2 rounded-full px-4 py-[5px] mb-4 text-[10px] font-bold uppercase tracking-[0.12em]"
                                style={{ background: "rgba(198,90,30,.1)", border: "1px solid rgba(198,90,30,.25)", color: "#E07B39" }}
                            >
                                <Triskelion size={12}/>
                                Intelligence Stack
                            </div>
                            <h2
                                className="font-serif font-bold text-[34px] sm:text-[42px] tracking-[-0.02em] leading-tight"
                                style={{ color: "#F5F2EC" }}
                            >
                                Four layers. One clinical diet workflow.
                            </h2>
                        </div>
                        <div className="flex flex-wrap gap-2">
                            {["HIPAA-aligned", "Audit-ready", "Versioned prescriptions"].map((item) => (
                                <span
                                    key={item}
                                    className="rounded-full px-3 py-1 text-[11px] font-semibold"
                                    style={{ color: "rgba(245,242,236,.72)", background: "rgba(255,255,255,.055)", border: "1px solid rgba(255,255,255,.1)" }}
                                >
                                    {item}
                                </span>
                            ))}
                        </div>
                    </div>

                    <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
                        {intelligenceModules.map(({ no, title, desc, signal }) => (
                            <div
                                key={no}
                                className="rounded-2xl p-5 transition-all duration-200 hover:-translate-y-0.5"
                                style={{ background: "linear-gradient(180deg, rgba(255,255,255,.055), rgba(255,255,255,.028))", border: "1px solid rgba(255,255,255,.1)" }}
                            >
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
                            </div>
                        ))}
                    </div>
                </div>
            </section>

            <section id="capabilities" className="relative z-10 max-w-[1320px] mx-auto px-6 sm:px-10 xl:px-16 py-20 scroll-mt-24">
                {/* Section header */}
                <div className="text-center mb-12">
                    <div
                        className="inline-flex items-center gap-2 rounded-full px-4 py-[5px] mb-4 text-[10px] font-bold uppercase tracking-[0.12em]"
                        style={{ background: "rgba(198,90,30,.1)", border: "1px solid rgba(198,90,30,.25)", color: "#E07B39" }}
                    >
                        <Triskelion size={12}/>
                        Platform Capabilities
                    </div>
                    <h2
                        className="font-serif font-bold text-[36px] sm:text-[42px] tracking-[-0.02em] leading-tight"
                        style={{ color: "#F5F2EC" }}
                    >
                        Built for Clinical Excellence
                    </h2>
                    <p className="text-[15px] mt-3 max-w-xl mx-auto leading-relaxed" style={{ color: "rgba(245,242,236,.42)" }}>
                        Every feature is purpose-built for the Ayurvedic clinical workflow.
                    </p>
                </div>

                <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
                    {features.map(({ icon: Icon, title, desc, color, bg, border }) => (
                        <div
                            key={title}
                            className="group rounded-2xl p-5 transition-all duration-200 hover:-translate-y-0.5"
                            style={{
                                background: "rgba(255,255,255,.045)",
                                border: `1px solid rgba(255,255,255,.1)`,
                            }}
                            onMouseEnter={(e) => { (e.currentTarget as HTMLDivElement).style.borderColor = border; }}
                            onMouseLeave={(e) => { (e.currentTarget as HTMLDivElement).style.borderColor = "rgba(255,255,255,.1)"; }}
                        >
                            <div className={`mb-4 flex h-10 w-10 items-center justify-center rounded-xl ${bg} ${color}`}>
                                <Icon size={18}/>
                            </div>
                            <p className="font-serif font-semibold text-[17px] text-amber-100 mb-2 leading-snug">{title}</p>
                            <p className="text-[12.5px] leading-relaxed" style={{ color: "rgba(245,242,236,.45)" }}>{desc}</p>
                        </div>
                    ))}
                </div>
            </section>

            {/* ── How It Works ─────────────────────────────────────────────── */}
            <section
                id="workflow"
                className="relative z-10 py-20"
                style={{ borderTop: "1px solid rgba(255,255,255,.07)", background: "rgba(0,0,0,.15)" }}
            >
                <div className="max-w-[1320px] mx-auto px-6 sm:px-10 xl:px-16">
                    <div className="text-center mb-14">
                        <div
                            className="inline-flex items-center gap-2 rounded-full px-4 py-[5px] mb-4 text-[10px] font-bold uppercase tracking-[0.12em]"
                            style={{ background: "rgba(198,90,30,.1)", border: "1px solid rgba(198,90,30,.25)", color: "#E07B39" }}
                        >
                            <Triskelion size={12}/>
                            The Process
                        </div>
                        <h2
                            className="font-serif font-bold text-[36px] sm:text-[42px] tracking-[-0.02em]"
                            style={{ color: "#F5F2EC" }}
                        >
                            How It Works
                        </h2>
                    </div>

                    <div className="flex flex-col sm:flex-row items-start gap-0">
                        {howItWorks.map(({ icon: Icon, no, title, desc }, i) => (
                            <div key={no} className="flex sm:flex-1 flex-row sm:flex-col items-start sm:items-center gap-4 sm:gap-3 sm:text-center w-full sm:w-auto">
                                {/* Icon box */}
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

                                {/* Text */}
                                <div className="flex-1 sm:flex-none">
                                    <p
                                        className="text-[10px] font-bold uppercase tracking-[0.1em] mb-1.5"
                                        style={{ color: "rgba(198,90,30,.65)" }}
                                    >Step {no}</p>
                                    <h3 className="font-serif font-bold text-[19px] mb-2" style={{ color: "#F5F2EC" }}>{title}</h3>
                                    <p className="text-[13px] leading-relaxed max-w-[240px] sm:mx-auto" style={{ color: "rgba(245,242,236,.42)" }}>{desc}</p>
                                </div>

                                {/* Dashed connector (between steps, desktop only) */}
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
                            </div>
                        ))}
                    </div>
                </div>
            </section>

            {/* ── Care portals ─────────────────────────────────────────────── */}
            <section id="portals" className="relative z-10 max-w-[1320px] mx-auto px-6 sm:px-10 xl:px-16 py-20 scroll-mt-24">
                <div className="text-center mb-12">
                    <div
                        className="inline-flex items-center gap-2 rounded-full px-4 py-[5px] mb-4 text-[10px] font-bold uppercase tracking-[0.12em]"
                        style={{ background: "rgba(198,90,30,.1)", border: "1px solid rgba(198,90,30,.25)", color: "#E07B39" }}
                    >
                        <Triskelion size={12}/>
                        Care Portals
                    </div>
                    <h2
                        className="font-serif font-bold text-[36px] sm:text-[42px] tracking-[-0.02em] leading-tight"
                        style={{ color: "#F5F2EC" }}
                    >
                        One platform for practitioners and patients.
                    </h2>
                    <p className="text-[15px] mt-3 max-w-xl mx-auto leading-relaxed" style={{ color: "rgba(245,242,236,.42)" }}>
                        Separate workflows keep clinical authorship with doctors while giving patients a clear prescribed plan.
                    </p>
                </div>
                <div className="grid grid-cols-1 lg:grid-cols-2 gap-5 items-stretch">
                    {portalJourneys.map(({ audience, title, desc, steps }) => (
                        <div
                            key={audience}
                            className="min-h-[388px] rounded-2xl p-6 sm:p-7 transition-all duration-200 hover:-translate-y-0.5 flex flex-col"
                            style={{ background: "rgba(255,255,255,.045)", border: "1px solid rgba(255,255,255,.1)" }}
                        >
                            <div className="flex items-center justify-between gap-3 mb-6 min-h-[32px]">
                                <span
                                    className="inline-flex items-center gap-2 rounded-full px-3 py-1 text-[10px] font-bold uppercase tracking-[0.12em] whitespace-nowrap"
                                    style={{ color: audience === "Doctor Portal" ? "#E07B39" : "#8CD6A8", background: "rgba(255,255,255,.05)", border: "1px solid rgba(255,255,255,.1)" }}
                                >
                                    {audience === "Doctor Portal" ? <Stethoscope size={12}/> : <User2 size={12}/>}
                                    {audience}
                                </span>
                                <span className="font-mono text-[10px] whitespace-nowrap" style={{ color: "rgba(245,242,236,.34)" }}>RasaCare v1</span>
                            </div>
                            <h2 className="font-serif font-bold text-[28px] sm:text-[32px] leading-tight mb-3 min-h-[82px]" style={{ color: "#F5F2EC" }}>
                                {title}
                            </h2>
                            <p className="text-[14px] leading-relaxed mb-7 min-h-[78px]" style={{ color: "rgba(245,242,236,.44)" }}>{desc}</p>
                            <div className="mt-auto grid grid-cols-1 sm:grid-cols-2 gap-2.5">
                                {steps.map((step) => (
                                    <div
                                        key={step}
                                        className="h-[48px] rounded-xl px-3 py-2 text-[12px] font-semibold flex items-center justify-center text-center leading-snug overflow-hidden"
                                        style={{ color: "rgba(245,242,236,.68)", background: "rgba(0,0,0,.22)", border: "1px solid rgba(255,255,255,.08)" }}
                                    >
                                        {step}
                                    </div>
                                ))}
                            </div>
                        </div>
                    ))}
                </div>
            </section>

            <section
                id="evidence"
                className="relative z-10 py-20 scroll-mt-24"
                style={{ borderTop: "1px solid rgba(255,255,255,.07)", borderBottom: "1px solid rgba(255,255,255,.07)", background: "linear-gradient(180deg, rgba(34,77,57,.13), rgba(0,0,0,.16))" }}
            >
                <div className="max-w-[1320px] mx-auto px-6 sm:px-10 xl:px-16">
                    <div className="grid grid-cols-1 lg:grid-cols-[0.82fr_1.18fr] gap-10 lg:gap-14 items-start">
                        <div>
                            <div
                                className="inline-flex items-center gap-2 rounded-full px-4 py-[5px] mb-5 text-[10px] font-bold uppercase tracking-[0.12em]"
                                style={{ background: "rgba(198,90,30,.1)", border: "1px solid rgba(198,90,30,.25)", color: "#E07B39" }}
                            >
                                <Triskelion size={12}/>
                                Evidence Layer
                            </div>
                            <h2 className="font-serif font-bold text-[34px] sm:text-[42px] tracking-[-0.02em] leading-tight mb-4" style={{ color: "#F5F2EC" }}>
                                Built around explainable Ayurvedic clinical reasoning.
                            </h2>
                            <p className="text-[15px] leading-relaxed mb-6" style={{ color: "rgba(245,242,236,.44)" }}>
                                The product is structured around diet intelligence for practitioners, grounded in Ayurvedic properties, clinical conditions, prescriptions, and patient follow-up.
                            </p>
                            <div className="grid grid-cols-2 gap-3">
                                {stats.slice(0, 4).map(({ val, label }) => (
                                    <div
                                        key={label}
                                        className="rounded-2xl p-4"
                                        style={{ background: "rgba(0,0,0,.2)", border: "1px solid rgba(255,255,255,.08)" }}
                                    >
                                        <p className="font-serif font-bold text-[25px] leading-none mb-1" style={{ color: "#C65A1E" }}>{val}</p>
                                        <p className="text-[10.5px] leading-snug" style={{ color: "rgba(245,242,236,.42)" }}>{label}</p>
                                    </div>
                                ))}
                            </div>
                        </div>

                        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 items-stretch">
                            {evidencePillars.map(({ title, desc, tag }) => (
                                <div
                                    key={title}
                                    className="min-h-[232px] rounded-2xl p-5 transition-all duration-200 hover:-translate-y-0.5 flex flex-col"
                                    style={{ background: "rgba(255,255,255,.045)", border: "1px solid rgba(255,255,255,.1)" }}
                                >
                                    <span
                                        className="inline-flex self-start rounded-full px-2.5 py-0.5 text-[10px] font-bold uppercase tracking-[0.08em] mb-5 h-[26px] items-center"
                                        style={{ color: "#8CD6A8", background: "rgba(45,140,82,.12)", border: "1px solid rgba(45,140,82,.2)" }}
                                    >
                                        {tag}
                                    </span>
                                    <h3 className="font-serif font-bold text-[20px] leading-snug mb-3 min-h-[52px]" style={{ color: "#F5F2EC" }}>{title}</h3>
                                    <p className="text-[13px] leading-relaxed flex-1" style={{ color: "rgba(245,242,236,.42)" }}>{desc}</p>
                                </div>
                            ))}
                        </div>
                    </div>
                </div>
            </section>

            <section id="trust" className="relative z-10 max-w-[1320px] mx-auto px-6 sm:px-10 xl:px-16 py-20 scroll-mt-24">
                <div
                    className="rounded-3xl p-6 sm:p-8 lg:p-10"
                    style={{ background: "linear-gradient(135deg, rgba(198,90,30,.12), rgba(45,140,82,.1))", border: "1px solid rgba(255,255,255,.1)" }}
                >
                    <div className="grid grid-cols-1 lg:grid-cols-[0.92fr_1.08fr] gap-8 lg:gap-12 items-center">
                        <div>
                            <div
                                className="inline-flex items-center gap-2 rounded-full px-4 py-[5px] mb-5 text-[10px] font-bold uppercase tracking-[0.12em]"
                                style={{ background: "rgba(255,255,255,.06)", border: "1px solid rgba(255,255,255,.1)", color: "#F5E6B3" }}
                            >
                                <Triskelion size={12}/>
                                Clinical Trust
                            </div>
                            <h2 className="font-serif font-bold text-[34px] sm:text-[44px] leading-tight tracking-[-0.02em] mb-4" style={{ color: "#F5F2EC" }}>
                                A safer posture for practitioner-led nutrition.
                            </h2>
                            <p className="text-[15px] leading-relaxed" style={{ color: "rgba(245,242,236,.46)" }}>
                                RasaCare is positioned as clinical decision support with HIPAA-aligned controls including live audit logging, role-based doctor/patient access, minimum necessary access, 15-minute inactivity timeout, and encrypted transit.
                            </p>
                        </div>

                        <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                            {safetySignals.map((signal) => (
                                <div
                                    key={signal}
                                    className="flex items-center gap-3 rounded-2xl p-4"
                                    style={{ background: "rgba(0,0,0,.2)", border: "1px solid rgba(255,255,255,.08)" }}
                                >
                                    <span
                                        className="h-2 w-2 rounded-full flex-shrink-0"
                                        style={{ background: "#8CD6A8", boxShadow: "0 0 12px rgba(140,214,168,.75)" }}
                                        aria-hidden="true"
                                    />
                                    <span className="text-[13px] font-semibold" style={{ color: "rgba(245,242,236,.7)" }}>{signal}</span>
                                </div>
                            ))}
                        </div>
                    </div>
                </div>
            </section>

            <section className="relative z-10 max-w-[1320px] mx-auto px-6 sm:px-10 xl:px-16 pb-20">
                <div
                    className="rounded-3xl px-6 py-8 sm:px-10 sm:py-10 flex flex-col lg:flex-row lg:items-center justify-between gap-6"
                    style={{ background: "rgba(0,0,0,.24)", border: "1px solid rgba(255,255,255,.09)" }}
                >
                    <div>
                        <div
                            className="inline-flex items-center gap-2 rounded-full px-4 py-[5px] mb-4 text-[10px] font-bold uppercase tracking-[0.12em]"
                            style={{ background: "rgba(198,90,30,.1)", border: "1px solid rgba(198,90,30,.25)", color: "#E07B39" }}
                        >
                            <Triskelion size={12}/>
                            Start with the first clinical version
                        </div>
                        <h2 className="font-serif font-bold text-[30px] sm:text-[38px] leading-tight" style={{ color: "#F5F2EC" }}>
                            Generate, review, and prescribe Ayurvedic diet plans with RasaCare.
                        </h2>
                    </div>
                    <div className="flex flex-wrap gap-3 flex-shrink-0">
                        <Link
                            href="/register"
                            className="inline-flex items-center gap-2 rounded-full px-7 py-3 text-[14px] font-bold text-white transition-all hover:-translate-y-px"
                            style={{ background: "linear-gradient(135deg, #C65A1E, #E07B39)", boxShadow: "0 6px 20px rgba(198,90,30,.35)" }}
                        >
                            Create Account <ArrowRight size={15}/>
                        </Link>
                        <Link
                            href="/login"
                            className="inline-flex items-center gap-2 rounded-full border border-white/18 px-7 py-3 text-[14px] font-semibold transition-all hover:bg-white/8"
                            style={{ color: "rgba(245,242,236,.82)" }}
                        >
                            Sign In
                        </Link>
                    </div>
                </div>
            </section>

            <footer
                className="relative z-10 py-10"
                style={{ borderTop: "1px solid rgba(255,255,255,.07)", background: "rgba(0,0,0,.18)" }}
            >
                <div className="max-w-[1320px] mx-auto px-6 sm:px-10 xl:px-16">
                    <div className="grid grid-cols-1 lg:grid-cols-[1.25fr_1fr_1fr_1fr] gap-8 pb-8">
                        <div>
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
                        </div>

                        {footerGroups.map(({ title, links }) => (
                            <div key={title}>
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
                            </div>
                        ))}
                    </div>

                    <div
                        className="flex flex-col md:flex-row md:items-center justify-between gap-3 pt-6"
                        style={{ borderTop: "1px solid rgba(255,255,255,.07)" }}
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
                    </div>

                    <div className="hidden">
                    <div className="flex items-center gap-2.5">
                        <RasaCareLogo size="sm" onDark={true} showTagline={false} />
                        <p className="text-[10px] font-serif italic mt-0.5" style={{ color: "rgba(245,242,236,.28)" }}>
                            Bridging Classical Wisdom with Clinical AI.
                        </p>
                    </div>
                    <div className="flex items-center gap-5 text-[12px]" style={{ color: "rgba(245,242,236,.3)" }}>
                        <Link href="/login"    className="hover:text-white/55 transition-colors">Sign In</Link>
                        <Link href="/register" className="hover:text-white/55 transition-colors">Register</Link>
                        <span>© 2025 RasaCare</span>
                        <span
                            className="font-mono text-[10px] px-2.5 py-0.5 rounded-full"
                            style={{ background: "rgba(255,255,255,.06)", border: "1px solid rgba(255,255,255,.08)", color: "rgba(245,242,236,.3)" }}
                        >v1.0</span>
                    </div>
                    </div>
                </div>
            </footer>
        </main>
    );
}
