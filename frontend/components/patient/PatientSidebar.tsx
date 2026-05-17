"use client";

import { useState } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { useAuth } from "@/contexts/AuthContext";
import { ClipboardList, User, HelpCircle, LogOut, Menu, X } from "lucide-react";
import { clsx } from "clsx";

const mainNavItems = [
    { name: "Diet Chart", href: "/patient/diet-chart", icon: ClipboardList },
    { name: "My Prescriptions", href: "/patient/prescriptions",  icon: ClipboardList },
];

const accountNavItems = [
    { name: "Profile", href: "/patient/profile", icon: User },
    { name: "Help",    href: "/contact",          icon: HelpCircle },
];

function getInitials(name: string | undefined) {
    if (!name) return "PT";
    return name
        .split(" ")
        .slice(0, 2)
        .map((n) => n[0])
        .join("")
        .toUpperCase();
}

export function PatientSidebar() {
    const pathname = usePathname();
    const { logout, user } = useAuth();
    const [isOpen, setIsOpen] = useState(false);

    const displayName = user?.user_metadata?.full_name || "Patient";
    const initials = getInitials(user?.user_metadata?.full_name);

    function NavItem({ name, href, icon: Icon }: { name: string; href: string; icon: React.ElementType }) {
        const isActive = pathname === href;
        return (
            <Link
                href={href}
                onClick={() => setIsOpen(false)}
                className={clsx(
                    "relative flex items-center gap-[11px] px-3 py-2.5 rounded-[10px] text-[13px] font-medium transition-all",
                    "border",
                    isActive
                        ? "bg-white/9 border-white/10 text-white font-semibold"
                        : "border-transparent text-white/55 hover:bg-white/6 hover:text-white/80"
                )}
            >
                {isActive && (
                    <span
                        className="absolute left-0 top-[20%] bottom-[20%] w-[3px] rounded-r-full bg-amber-400"
                        aria-hidden="true"
                    />
                )}
                <Icon
                    size={17}
                    className={clsx("flex-shrink-0 transition-colors", isActive ? "text-amber-400" : "text-white/40")}
                />
                <span>{name}</span>
            </Link>
        );
    }

    return (
        <>
            {/* Mobile toggle */}
            <button
                className="md:hidden fixed top-4 left-4 z-50 p-2 bg-[#0e2d1e] rounded-lg shadow-lg border border-white/15 text-white/80 focus:outline-none"
                onClick={() => setIsOpen(!isOpen)}
                aria-label="Toggle sidebar"
            >
                {isOpen ? <X size={22} /> : <Menu size={22} />}
            </button>

            {/* Mobile overlay */}
            {isOpen && (
                <div
                    className="fixed inset-0 bg-black/60 z-40 md:hidden backdrop-blur-sm"
                    onClick={() => setIsOpen(false)}
                />
            )}

            {/* Sidebar container */}
            <div
                className={clsx(
                    "rc-sidebar fixed inset-y-0 left-0 z-40 w-64 flex flex-col transition-transform duration-200 ease-in-out md:translate-x-0",
                    isOpen ? "translate-x-0" : "-translate-x-full"
                )}
                style={{ background: "#0e2d1e" }}
            >
                {/* Decorative glow */}
                <div
                    className="absolute -top-16 -right-16 w-[180px] h-[180px] rounded-full pointer-events-none"
                    style={{ background: "radial-gradient(circle, rgba(251,191,36,.13) 0%, transparent 65%)" }}
                    aria-hidden="true"
                />

                {/* Header / Brand */}
                <div className="p-5 border-b border-white/8 flex-shrink-0">
                    <div className="flex items-center gap-2.5">
                        <div
                            className="w-[34px] h-[34px] rounded-[9px] flex items-center justify-center font-serif font-bold text-[16px] text-[#0e2d1e] flex-shrink-0"
                            style={{
                                background: "linear-gradient(135deg, #FBBF24, #d4a017)",
                                boxShadow: "0 2px 8px rgba(251,191,36,.3)",
                            }}
                        >
                            R
                        </div>
                        <div>
                            <p className="font-serif font-bold text-[20px] text-[#fff8ef] tracking-[-0.02em] leading-none">RasaCare</p>
                            <p className="text-[10px] text-white/38 uppercase tracking-[0.06em] font-sans mt-0.5">Patient Portal</p>
                        </div>
                    </div>
                </div>

                {/* Avatar card */}
                <div className="mx-4 mt-4 flex-shrink-0">
                    <div
                        className="flex items-center gap-2.5 p-3 rounded-xl border border-white/10 bg-white/6"
                    >
                        <div
                            className="w-9 h-9 rounded-full flex items-center justify-center font-sans font-bold text-[13px] text-white flex-shrink-0 border border-white/15"
                            style={{ background: "linear-gradient(135deg, #2D8C52, #1a5e35)" }}
                        >
                            {initials}
                        </div>
                        <div className="flex-1 min-w-0">
                            <p className="text-[13px] font-semibold text-white truncate">{displayName}</p>
                            <p className="text-[11px] text-white/40 mt-0.5 truncate">{user?.email}</p>
                        </div>
                        <div className="w-[7px] h-[7px] rounded-full bg-green-400 border border-[#0e2d1e] flex-shrink-0" />
                    </div>
                </div>

                {/* Navigation */}
                <nav className="flex-1 px-3 py-4 overflow-y-auto">
                    {/* Main section */}
                    <p className="text-[9px] font-bold uppercase tracking-[0.12em] text-white/28 px-2 pb-2 mb-1">
                        My Health
                    </p>
                    <div className="flex flex-col gap-0.5">
                        {/* PENDING: backend — restore when adherence API is ready */}
                        {/* Daily Plan nav item hidden until adherence tracking is wired. */}
                        {/* PENDING: backend — restore when adherence API is ready */}
                        {/* Log Adherence nav item hidden until adherence tracking is wired. */}
                        {mainNavItems.map((item) => (
                            <NavItem key={item.name} {...item} />
                        ))}
                    </div>

                    {/* Account section */}
                    <p className="text-[9px] font-bold uppercase tracking-[0.12em] text-white/28 px-2 pb-2 mt-5 mb-1">
                        Account
                    </p>
                    <div className="flex flex-col gap-0.5">
                        {accountNavItems.map((item) => (
                            <NavItem key={item.name} {...item} />
                        ))}
                    </div>
                </nav>

                {/* Sign out */}
                <div className="px-3 pb-4 flex-shrink-0">
                    <button
                        onClick={() => logout()}
                        className="w-full flex items-center gap-2.5 px-3 py-2.5 rounded-[10px] text-[13px] border transition-colors"
                        style={{
                            color: "rgba(255,100,80,0.7)",
                            borderColor: "rgba(255,100,80,0.12)",
                            background: "rgba(255,80,60,0.04)",
                        }}
                        onMouseEnter={(e) => {
                            (e.currentTarget as HTMLButtonElement).style.background = "rgba(255,80,60,0.09)";
                        }}
                        onMouseLeave={(e) => {
                            (e.currentTarget as HTMLButtonElement).style.background = "rgba(255,80,60,0.04)";
                        }}
                    >
                        <LogOut size={16} className="flex-shrink-0" />
                        <span>Sign Out</span>
                    </button>
                </div>

                {/* Bottom fade */}
                <div
                    className="absolute bottom-0 left-0 right-0 h-20 pointer-events-none"
                    style={{ background: "linear-gradient(to top, rgba(0,0,0,.3), transparent)" }}
                    aria-hidden="true"
                />
            </div>
        </>
    );
}
