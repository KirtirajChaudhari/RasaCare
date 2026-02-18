"use client";

import { useEffect, useState } from "react";
import { FileText, Download, Calendar } from "lucide-react";
import { api } from "@/lib/api";
import { useAuth } from "@/contexts/AuthContext";
import { BackendReconnectCard } from "@/components/shared/BackendReconnectCard";

export function MyPrescriptions() {
    const [prescriptions, setPrescriptions] = useState<any[]>([]);
    const [loading, setLoading] = useState(true);
    const { loading: authLoading, hasBackendToken, role } = useAuth();

    useEffect(() => {
        if (authLoading || !hasBackendToken || role !== "patient") return;

        const load = async () => {
            try {
                setLoading(true);
                const me = await api.getMyProfile();
                const items = await api.getPatientDiet(me.id);
                setPrescriptions(items);
            } finally {
                setLoading(false);
            }
        };

        load();
    }, [authLoading, hasBackendToken, role]);

    if (!authLoading && role === "patient" && !hasBackendToken) {
        return <BackendReconnectCard role="patient" className="max-w-2xl" />;
    }

    return (
        <div className="space-y-6">
            <h1 className="text-2xl font-bold text-gray-900">My Prescriptions</h1>

            <div className="bg-white rounded-xl shadow-sm border border-gray-200 overflow-hidden">
                {loading ? (
                    <div className="p-8 text-center text-gray-500">Loading prescriptions...</div>
                ) : prescriptions.length === 0 ? (
                    <div className="p-8 text-center text-gray-500">No prescriptions found.</div>
                ) : (
                    <div className="divide-y divide-gray-100">
                        {prescriptions.map((p, index) => (
                            <div
                                key={p.id || p.diet_plan_id || `${p.created_at}-${index}`}
                                className="p-4 flex items-center justify-between hover:bg-gray-50 transition"
                            >
                                <div>
                                    <div className="flex items-center gap-2 text-gray-900 font-medium">
                                        <Calendar size={16} className="text-green-600" />
                                        <span>Prescribed on {new Date(p.created_at).toLocaleString()}</span>
                                    </div>
                                    <div className="text-sm text-gray-500 mt-1">
                                        Status: <span className="capitalize">{p.status}</span>
                                    </div>
                                </div>

                                <div className="flex gap-2">
                                    <button className="p-2 text-gray-400 hover:text-green-600 hover:bg-green-50 rounded-lg transition" title="View Details">
                                        <FileText size={20} />
                                    </button>
                                    <button className="p-2 text-gray-400 hover:text-green-600 hover:bg-green-50 rounded-lg transition" title="Download PDF (coming soon)">
                                        <Download size={20} />
                                    </button>
                                </div>
                            </div>
                        ))}
                    </div>
                )}
            </div>
        </div>
    );
}
