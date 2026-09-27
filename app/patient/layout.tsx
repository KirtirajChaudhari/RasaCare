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
            <main className="flex-1 p-4 pt-16 sm:p-6 sm:pt-16 md:p-8 md:pt-8 overflow-y-auto md:ml-64">
                {children}
            </main>
        </div>
    );
}
