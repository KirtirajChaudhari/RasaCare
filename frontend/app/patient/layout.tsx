"use client";

import { PatientSidebar } from "@/components/patient/PatientSidebar";

export default function PatientLayout({
    children,
}: {
    children: React.ReactNode;
}) {
    return (
        <div className="flex h-screen overflow-hidden" style={{ background: "#FFFFFF" }}>
            <PatientSidebar />
            <main className="flex-1 p-8 overflow-y-auto md:ml-64" style={{ color: "#000000" }}>
                {children}
            </main>
        </div>
    );
}
