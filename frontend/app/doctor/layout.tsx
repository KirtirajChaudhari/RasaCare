"use client";

import { Sidebar } from "@/components/shared/Sidebar";

export default function DoctorLayout({
    children,
}: {
    children: React.ReactNode;
}) {
    return (
        <div className="flex h-screen overflow-hidden" style={{ background: "var(--rc-surface)" }}>
            <Sidebar />
            <main className="flex-1 p-8 overflow-y-auto md:ml-64" style={{ color: "var(--rc-ink)" }}>
                {children}
            </main>
        </div>
    );
}
