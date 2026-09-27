"use client";

import { PatientSidebar } from "@/components/patient/PatientSidebar";

export default function PatientLayout({
    children,
}: {
    children: React.ReactNode;
}) {
    return (
        <div className="flex h-screen overflow-hidden" style={{ background: "var(--rc-surface)" }}>
            <PatientSidebar />
            <main className="flex-1 p-8 overflow-y-auto md:ml-64" style={{ color: "var(--rc-ink)" }}>
                {children}
            </main>
        </div>
    );
}
