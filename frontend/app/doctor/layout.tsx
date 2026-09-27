"use client";

import { Sidebar } from "@/components/shared/Sidebar";

export default function DoctorLayout({
    children,
}: {
    children: React.ReactNode;
}) {
    return (
        <div className="flex h-screen overflow-hidden" style={{ background: "#FFFFFF" }}>
            <Sidebar />
            <main className="flex-1 p-8 overflow-y-auto md:ml-64" style={{ color: "#000000" }}>
                {children}
            </main>
        </div>
    );
}
