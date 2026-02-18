"use client";

import { useState } from "react"; // Added useState
import Link from "next/link";
import { usePathname } from "next/navigation";
import { useAuth } from "@/contexts/AuthContext";
import { Users, FileText, ClipboardList, Activity, LogOut, User, Menu, X } from "lucide-react"; // Added Menu, X
import { clsx } from "clsx";

const navItems = [
    { name: "Patients", href: "/doctor/dashboard", icon: Users },
    { name: "Diet Generator", href: "/doctor/diet-generator", icon: Activity },
    { name: "Herbs & Recipes", href: "/doctor/herbs", icon: FileText },
    { name: "Prescriptions", href: "/doctor/prescriptions", icon: ClipboardList },
    { name: "Audit Logs", href: "/doctor/audit", icon: FileText },
];

export function Sidebar() {
    const pathname = usePathname();
    const { logout, user } = useAuth();
    const [isOpen, setIsOpen] = useState(false); // Mobile state

    return (
        <>
            {/* Mobile Menu Button - Fixed relative to viewport */}
            <button
                className="md:hidden fixed top-4 left-4 z-50 p-2 bg-white rounded-lg shadow-md border border-gray-200 text-gray-600 focus:outline-none"
                onClick={() => setIsOpen(!isOpen)}
            >
                {isOpen ? <X size={24} /> : <Menu size={24} />}
            </button>

            {/* Overlay for mobile */}
            {isOpen && (
                <div
                    className="fixed inset-0 bg-black bg-opacity-50 z-40 md:hidden"
                    onClick={() => setIsOpen(false)}
                />
            )}

            {/* Sidebar Container */}
            <div className={clsx(
                "fixed inset-y-0 left-0 z-40 w-64 bg-white border-r transform transition-transform duration-200 ease-in-out md:translate-x-0 md:static md:flex md:flex-col md:h-screen",
                isOpen ? "translate-x-0" : "-translate-x-full"
            )}>
                <div className="p-6 border-b flex justify-between items-center md:block">
                    <div>
                        <h2 className="text-2xl font-bold text-green-800">RasaCare</h2>
                        <p className="text-sm text-gray-500">Doctor Portal</p>
                    </div>
                </div>

                <nav className="flex-1 p-4 space-y-2 overflow-y-auto">
                    {navItems.map((item) => {
                        const Icon = item.icon;
                        const isActive = pathname === item.href || pathname.startsWith(item.href + "/");

                        return (
                            <Link
                                key={item.name}
                                href={item.href}
                                onClick={() => setIsOpen(false)} // Close on navigate
                                className={clsx(
                                    "flex items-center gap-3 px-4 py-3 rounded-lg transition-colors",
                                    isActive
                                        ? "bg-green-50 text-green-700 font-medium"
                                        : "text-gray-600 hover:bg-gray-50 hover:text-gray-900"
                                )}
                            >
                                <Icon size={20} />
                                <span>{item.name}</span>
                            </Link>
                        );
                    })}
                </nav>

                <div className="p-4 border-t space-y-2 bg-white">
                    <Link href="/doctor/profile" className="flex items-center gap-3 px-4 py-3 text-gray-600 hover:bg-gray-50 rounded-lg">
                        <User size={20} />
                        <div className="flex flex-col">
                            <span className="text-sm font-medium">{user?.user_metadata?.full_name || "Doctor"}</span>
                            <span className="text-xs text-gray-400">View Profile</span>
                        </div>
                    </Link>
                    <button
                        onClick={() => logout()}
                        className="w-full flex items-center gap-3 px-4 py-3 text-red-600 hover:bg-red-50 rounded-lg"
                    >
                        <LogOut size={20} />
                        <span>Logout</span>
                    </button>
                </div>
            </div>
        </>
    );
}
