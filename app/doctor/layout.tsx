"use client";

import { Sidebar } from "@/components/shared/Sidebar";

export default function DoctorLayout({
    children,
}: {
    children: React.ReactNode;
}) {
    return (
        <div className="flex bg-gray-50 h-screen overflow-hidden">
            <Sidebar />
            <main className="flex-1 p-4 pt-16 sm:p-6 sm:pt-16 md:p-8 md:pt-8 overflow-y-auto md:ml-64">
                {children}
            </main>
        </div>
    );
}
