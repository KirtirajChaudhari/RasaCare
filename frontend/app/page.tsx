"use client";

import Link from "next/link";
import { ArrowRight, Leaf, ShieldCheck, FlaskConical, BookOpenText, Stethoscope, User2, Database, Activity } from "lucide-react";

// ── Logo mark — petal SVG, matches auth pages exactly ──────────────────────
function LogoMark({ size = 32 }: { size?: number }) {
    return (
        <svg width={size} height={size} viewBox="0 0 96 96" fill="none" aria-hidden="true">
            <defs>
                <linearGradient id="lmp1" x1="0%" y1="0%" x2="100%" y2="100%">
                    <stop offset="0%" stopColor="#C65A1E"/>
                    <stop offset="100%" stopColor="#E07B39"/>
                </linearGradient>
                <linearGradient id="lmp2" x1="0%" y1="0%" x2="100%" y2="100%">
                    <stop offset="0%" stopColor="#E07B39"/>
                    <stop offset="100%" stopColor="#C65A1E"/>
                </linearGradient>
                <radialGradient id="lmg" cx="50%" cy="50%" r="50%">
                    <stop offset="0%" stopColor="#C65A1E" stopOpacity=".22"/>
                    <stop offset="100%" stopColor="#C65A1E" stopOpacity="0"/>
                </radialGradient>
            </defs>
            <circle cx="48" cy="48" r="44" fill="url(#lmg)"/>
            <path d="M 20 48 C 20 24, 36 14, 52 20 C 40 30, 30 36, 20 48 Z" fill="url(#lmp1)" opacity=".95"/>
            <path d="M 20 48 C 20 72, 36 82, 52 76 C 40 66, 30 60, 20 48 Z" fill="url(#lmp2)" opacity=".85"/>
            <circle cx="20" cy="48" r="3.5" fill="#FAF7F2"/>
        </svg>
    );
}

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

const stats = [
    { val: "87.9%", label: "Prakriti Classification Accuracy" },
    { val: "285",   label: "Ayurvedic Foods Encoded" },
    { val: "31",    label: "Clinical Conditions" },
    { val: "25k+",  label: "Knowledge Graph Triples" },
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
        desc: "285-food Ayurvedic knowledge base with Rasa, Guna, Virya & Vipaka rules generates the personalised plan.",
    },
    {
        icon: Activity,
        no: "03",
        title: "Prescription & Tracking",
        desc: "Patient views their plan, logs daily wellness, and the practitioner refines it over time.",
    },
];

export default function Home() {
    return (
        <main
            className="relative min-h-screen overflow-x-hidden text-white font-sans"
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
                className="relative z-20 flex items-center justify-between px-6 sm:px-10 xl:px-16 py-4"
                style={{
                    position: "sticky", top: 0,
                    background: "rgba(28,26,23,.88)",
                    backdropFilter: "blur(16px)",
                    WebkitBackdropFilter: "blur(16px)",
                    borderBottom: "1px solid rgba(255,255,255,.07)",
                }}
            >
                {/* Logo */}
                <div className="flex items-center gap-2.5">
                    <LogoMark size={30}/>
                    <span
                        className="font-serif font-bold text-[21px] tracking-[-0.025em] leading-none"
                        style={{ color: "#F5F2EC" }}
                    >
                        Rasa<span style={{ color: "#C65A1E" }}>Care</span>
                    </span>
                </div>

                {/* Nav actions */}
                <div className="flex items-center gap-2.5">
                    <Link
                        href="/login"
                        className="rounded-full border border-white/20 px-5 py-2 text-[13px] font-medium transition-all hover:bg-white/8 hover:border-white/35"
                        style={{ color: "rgba(245,242,236,.8)" }}
                    >
                        Sign In
                    </Link>
                    <Link
                        href="/register"
                        className="rounded-full px-5 py-2 text-[13px] font-bold text-white transition-all hover:-translate-y-px"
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
            <section className="relative z-10 max-w-[1320px] mx-auto px-6 sm:px-10 xl:px-16 pt-16 pb-20 flex items-center gap-12 lg:gap-16">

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
                        RasaCare fuses classical Ayurvedic wisdom with modern AI — empowering practitioners to deliver precise,{" "}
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
                            className="inline-flex items-center gap-1.5 rounded-full px-3 py-[5px] text-[11px] font-mono"
                            style={{ color: "rgba(245,242,236,.32)", background: "rgba(255,255,255,.05)", border: "1px solid rgba(255,255,255,.1)" }}
                        >
                            87.9% accuracy
                        </span>
                    </div>
                </div>

                {/* Right: animated mandala (desktop only) */}
                <HeroVisual />
            </section>

            {/* ── Stats strip ──────────────────────────────────────────────── */}
            <div
                className="relative z-10"
                style={{ borderTop: "1px solid rgba(255,255,255,.08)", background: "rgba(0,0,0,.22)", backdropFilter: "blur(12px)" }}
            >
                <div className="max-w-[1320px] mx-auto px-6 sm:px-10 xl:px-16 grid grid-cols-2 sm:grid-cols-4">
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
            <section className="relative z-10 max-w-[1320px] mx-auto px-6 sm:px-10 xl:px-16 py-20">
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

            {/* ── Footer ───────────────────────────────────────────────────── */}
            <footer
                className="relative z-10 py-6"
                style={{ borderTop: "1px solid rgba(255,255,255,.07)", background: "rgba(0,0,0,.18)" }}
            >
                <div className="max-w-[1320px] mx-auto px-6 sm:px-10 xl:px-16 flex flex-col sm:flex-row items-center justify-between gap-3">
                    <div className="flex items-center gap-2.5">
                        <LogoMark size={20}/>
                        <div>
                            <p className="font-serif font-bold text-[15px] tracking-[-0.02em]" style={{ color: "#F5F2EC" }}>
                                Rasa<span style={{ color: "#C65A1E" }}>Care</span>
                            </p>
                            <p className="text-[10px] font-serif italic" style={{ color: "rgba(245,242,236,.28)" }}>
                                Bridging Classical Wisdom with Clinical AI.
                            </p>
                        </div>
                    </div>
                    <div className="flex items-center gap-5 text-[12px]" style={{ color: "rgba(245,242,236,.3)" }}>
                        <Link href="/login"    className="hover:text-white/55 transition-colors">Sign In</Link>
                        <Link href="/register" className="hover:text-white/55 transition-colors">Register</Link>
                        <span>© 2026 RasaCare</span>
                        <span
                            className="font-mono text-[10px] px-2.5 py-0.5 rounded-full"
                            style={{ background: "rgba(255,255,255,.06)", border: "1px solid rgba(255,255,255,.08)", color: "rgba(245,242,236,.3)" }}
                        >v1.0</span>
                    </div>
                </div>
            </footer>
        </main>
    );
}
