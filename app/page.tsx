"use client";

import Link from "next/link";
import { ArrowRight, Leaf } from "lucide-react";
import { Cormorant_Garamond, Manrope } from "next/font/google";

const headingFont = Cormorant_Garamond({ subsets: ["latin"], weight: ["600", "700"] });
const bodyFont = Manrope({ subsets: ["latin"], weight: ["400", "500", "600"] });

const heroBackgroundImage =
    "https://images.unsplash.com/photo-1504753793650-d4a2b783c15e?auto=format&fit=crop&w=2000&q=80";

export default function Home() {
    const handleDemoMode = () => {
        localStorage.setItem("isDemo", "true");
        window.location.href = "/login";
    };

    return (
        <main
            className={`${bodyFont.className} relative min-h-screen overflow-hidden bg-[#f2efe6] text-white`}
        >
            <div className="absolute inset-0" aria-hidden="true">
                <div
                    className="absolute inset-0"
                    style={{
                        backgroundImage: `url(${heroBackgroundImage})`,
                        backgroundSize: "cover",
                        backgroundPosition: "center",
                        filter: "saturate(1.2) contrast(1.05)",
                    }}
                />
                <div className="absolute inset-0 bg-gradient-to-br from-[#0c3c2e]/90 via-[#154d36]/85 to-[#f2efe6]/90" />
                <div
                    className="absolute inset-0 opacity-30"
                    style={{
                        backgroundImage:
                            "radial-gradient(circle at 15% 20%, rgba(255,255,255,0.45), transparent 45%), radial-gradient(circle at 80% 0%, rgba(226,194,118,0.35), transparent 35%)",
                    }}
                />
                <div className="absolute inset-x-0 bottom-0 h-64 bg-gradient-to-t from-[#f2efe6] to-transparent" />
            </div>

            <div className="relative z-10 flex min-h-screen items-center justify-center px-6 py-16">
                <div className="w-full max-w-6xl grid gap-12 lg:grid-cols-[1.15fr,0.85fr] items-center">
                    <div className="space-y-8">
                        <p className="text-sm uppercase tracking-[0.45em] text-amber-200/80">
                            Ayurvedic Intelligence
                        </p>
                        <div className="space-y-6">
                            <h1
                                className={`${headingFont.className} text-4xl md:text-6xl leading-tight text-[#fff8ef] drop-shadow-lg`}
                            >
                                The Future of Ayurvedic Nutrition
                            </h1>
                            <p className="text-lg md:text-xl text-[#f6f1df] max-w-2xl">
                                RasaCare integrates ancient wisdom with modern science to help you create personalized,
                                dosha-balanced diet plans for your clients.
                            </p>
                        </div>

                        <div className="rounded-3xl border border-white/20 bg-white/10 p-6 backdrop-blur-lg shadow-2xl max-w-3xl">
                            <div className="flex items-start gap-4">
                                <div className="flex h-12 w-12 items-center justify-center rounded-full bg-amber-200/20 text-amber-100">
                                    <Leaf size={24} />
                                </div>
                                <div className="space-y-2">
                                    <p className={`${headingFont.className} text-2xl text-amber-100`}>
                                        A Holistic Approach to Wellness
                                    </p>
                                    <p className="text-sm text-[#fefcf3]">
                                        Manage patients, analyze nutrients, and generate holistic diet plans effortlessly.
                                    </p>
                                </div>
                            </div>
                        </div>

                        <div className="flex flex-wrap gap-4">
                            <Link
                                href="/register"
                                className="flex items-center gap-2 rounded-full bg-amber-300 px-8 py-3 font-semibold text-[#1d2b20] shadow-xl shadow-amber-900/20 transition hover:bg-amber-200"
                            >
                                Get Started for Free
                                <ArrowRight size={18} />
                            </Link>
                            <Link
                                href="/login"
                                className="rounded-full border border-white/50 px-8 py-3 font-semibold text-white transition hover:bg-white/10"
                            >
                                Login to Portal
                            </Link>
                            <button
                                onClick={handleDemoMode}
                                className="rounded-full border border-transparent px-8 py-3 font-semibold text-amber-100 transition hover:bg-white/10"
                            >
                                Demo Mode
                            </button>
                        </div>
                    </div>

                    <div className="relative">
                        <div className="rounded-[32px] border border-white/30 bg-[#fdf9f0]/90 p-8 text-[#1f2617] shadow-2xl">
                            <p className={`${headingFont.className} text-3xl text-[#224d39]`}>
                                Crafted for Ayurvedic Experts
                            </p>
                            <p className="mt-4 text-base text-[#4a4d3c]">
                                Visualize dosha balance, prescribe healing herbs, and deliver printable plans enriched with
                                nutrient intelligence and seasonal guidance.
                            </p>
                            <div className="mt-8 grid gap-6 md:grid-cols-2">
                                <div className="rounded-2xl bg-white/80 p-4 shadow-md">
                                    <p className="text-sm text-[#7c6f57]">Patient Journeys</p>
                                    <p className="text-3xl font-semibold text-[#1f382a]">+180</p>
                                    <span className="text-xs text-[#7c6f57]">Active holistic plans</span>
                                </div>
                                <div className="rounded-2xl bg-white/80 p-4 shadow-md">
                                    <p className="text-sm text-[#7c6f57]">Herbal Insights</p>
                                    <p className="text-3xl font-semibold text-[#1f382a]">65+</p>
                                    <span className="text-xs text-[#7c6f57]">Curated botanicals</span>
                                </div>
                            </div>
                            <div className="mt-8 rounded-2xl border border-dashed border-[#d8c8a8] p-5 text-sm text-[#4a4d3c]">
                                Syncs seamlessly with your patient dashboards, prescription logs, and PDF plan generator.
                            </div>
                        </div>
                    </div>
                </div>
            </div>

            <div className="relative z-10 pb-8 text-center text-sm text-white/70">
                © 2026 RasaCare. All rights reserved.
            </div>
        </main>
    );
}
