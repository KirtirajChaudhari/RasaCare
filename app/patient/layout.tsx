"use client";

import { PatientSidebar } from "@/components/patient/PatientSidebar";

export default function PatientLayout({
    children,
}: {
    children: React.ReactNode;
}) {
    return (
        <div className="flex bg-gray-50 h-screen overflow-hidden">
            <PatientSidebar />
            <main className="flex-1 p-8 overflow-y-auto md:ml-64">
                {children}
            </main>
        </div>
    );
}
