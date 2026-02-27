"use client";

import Link from "next/link";
import { ArrowRight, Leaf, ShieldCheck, FlaskConical, BookOpenText } from "lucide-react";
import { Cormorant_Garamond, Manrope } from "next/font/google";

const headingFont = Cormorant_Garamond({ subsets: ["latin"], weight: ["600", "700"] });
const bodyFont = Manrope({ subsets: ["latin"], weight: ["400", "500", "600"] });

// Ayurvedic herbs & spices still life — mortar, turmeric, dried botanicals
const heroBackgroundImage =
    "https://images.unsplash.com/photo-1515023115689-589c33041d3c?auto=format&fit=crop&w=2000&q=80";

const features = [
    {
        icon: Leaf,
        title: "Dosha Intelligence",
        desc: "AI-driven Prakriti analysis balancing Vata, Pitta & Kapha for every patient.",
    },
    {
        icon: FlaskConical,
        title: "Nutrient Analytics",
        desc: "Deep nutritional profiling fused with classical Ayurvedic food properties.",
    },
    {
        icon: BookOpenText,
        title: "Personalised Plans",
        desc: "Printable, season-aware diet prescriptions tailored to individual constitutions.",
    },
    {
        icon: ShieldCheck,
        title: "Clinical-Grade Records",
        desc: "Secure patient management, prescription logs, and audit-ready history.",
    },
];

export default function Home() {
    return (
        <main
            className={`${bodyFont.className} relative min-h-screen overflow-hidden bg-[#0e2d1e] text-white`}
        >
            {/* ── Background ──────────────────────────────────────────── */}
            <div className="absolute inset-0" aria-hidden="true">
                <div
                    className="absolute inset-0"
                    style={{
                        backgroundImage: `url(${heroBackgroundImage})`,
                        backgroundSize: "cover",
                        backgroundPosition: "center top",
                        filter: "saturate(0.9) brightness(0.55)",
                    }}
                />
                {/* Deep forest-green + warm gold gradient layer */}
                <div className="absolute inset-0 bg-gradient-to-br from-[#0a2618]/85 via-[#113626]/75 to-[#1a4a2a]/80" />
                {/* Subtle gold accent top-right */}
                <div
                    className="absolute inset-0 opacity-25"
                    style={{
                        backgroundImage:
                            "radial-gradient(ellipse at 85% 5%, rgba(213,175,75,0.55), transparent 45%), radial-gradient(ellipse at 10% 90%, rgba(255,255,255,0.08), transparent 40%)",
                    }}
                />
                {/* Bottom fade into page */}
                <div className="absolute inset-x-0 bottom-0 h-56 bg-gradient-to-t from-[#0a2618] to-transparent" />
            </div>

            {/* ── Nav strip ───────────────────────────────────────────── */}
            <div className="relative z-10 flex items-center justify-between px-8 py-5 max-w-7xl mx-auto">
                <span className={`${headingFont.className} text-2xl text-amber-200 tracking-wide`}>
                    RasaCare
                </span>
                <div className="flex gap-3">
                    <Link
                        href="/login"
                        className="rounded-full border border-white/30 px-5 py-2 text-sm font-medium text-white/90 transition hover:bg-white/10"
                    >
                        Sign In
                    </Link>
                    <Link
                        href="/register"
                        className="rounded-full bg-amber-400 px-5 py-2 text-sm font-semibold text-[#1a2e1a] shadow-lg transition hover:bg-amber-300"
                    >
                        Register
                    </Link>
                </div>
            </div>

            {/* ── Hero ────────────────────────────────────────────────── */}
            <div className="relative z-10 flex flex-col items-center justify-center px-6 pt-16 pb-24 text-center max-w-4xl mx-auto">
                <span className="mb-5 inline-block rounded-full border border-amber-300/40 bg-amber-300/10 px-5 py-1.5 text-xs uppercase tracking-[0.4em] text-amber-200">
                    Ayurvedic Clinical Intelligence
                </span>

                <h1 className={`${headingFont.className} text-5xl md:text-7xl leading-[1.1] text-[#fff8ef] drop-shadow-xl mb-6`}>
                    The Future of<br />
                    <span className="text-amber-300">Ayurvedic Nutrition</span>
                </h1>

                <p className="text-lg md:text-xl text-[#d8f0e0]/80 max-w-2xl mb-10">
                    RasaCare fuses classical Ayurvedic wisdom with modern nutrient science — empowering practitioners to deliver precise, dosha-balanced diet care.
                </p>

                <div className="flex flex-wrap justify-center gap-4 mb-16">
                    <Link
                        href="/register"
                        className="flex items-center gap-2 rounded-full bg-amber-400 px-9 py-3.5 font-semibold text-[#1a2e1a] shadow-xl shadow-amber-900/30 transition hover:bg-amber-300"
                    >
                        Get Started
                        <ArrowRight size={18} />
                    </Link>
                    <Link
                        href="/login"
                        className="rounded-full border border-white/40 px-9 py-3.5 font-semibold text-white transition hover:bg-white/10"
                    >
                        Practitioner Login
                    </Link>
                </div>

                {/* Feature Cards */}
                <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 w-full max-w-5xl text-left">
                    {features.map(({ icon: Icon, title, desc }) => (
                        <div
                            key={title}
                            className="rounded-2xl border border-white/15 bg-white/8 p-5 backdrop-blur-sm hover:bg-white/12 transition"
                            style={{ background: "rgba(255,255,255,0.06)" }}
                        >
                            <div className="mb-3 flex h-9 w-9 items-center justify-center rounded-xl bg-amber-300/20 text-amber-200">
                                <Icon size={18} />
                            </div>
                            <p className={`${headingFont.className} text-lg text-amber-100 mb-1`}>{title}</p>
                            <p className="text-xs text-white/60 leading-relaxed">{desc}</p>
                        </div>
                    ))}
                </div>
            </div>

            {/* ── Stats bar ───────────────────────────────────────────── */}
            <div className="relative z-10 border-t border-white/10 bg-black/20 backdrop-blur-sm">
                <div className="mx-auto max-w-4xl grid grid-cols-3 divide-x divide-white/10 py-6 text-center">
                    {[
                        { val: "65+", label: "Curated Botanicals" },
                        { val: "3", label: "Dosha Profiles" },
                        { val: "100%", label: "Evidence-Backed" },
                    ].map(({ val, label }) => (
                        <div key={label} className="px-6">
                            <p className={`${headingFont.className} text-3xl text-amber-300`}>{val}</p>
                            <p className="text-xs text-white/50 mt-1">{label}</p>
                        </div>
                    ))}
                </div>
            </div>

            {/* ── Footer ──────────────────────────────────────────────── */}
            <div className="relative z-10 py-6 text-center text-xs text-white/30">
                © 2026 RasaCare · All rights reserved
            </div>
        </main>
    );
}

