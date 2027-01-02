"use client";

import { useEffect, useState } from "react";
import { Download, Calendar, Eye } from "lucide-react";
import { useRouter } from "next/navigation";
import { api, PatientDietItem } from "@/lib/api";
import { formatDateTime } from "@/lib/formatDate";
import { useAuth } from "@/contexts/AuthContext";
import { BackendReconnectCard } from "@/components/shared/BackendReconnectCard";


export function MyPrescriptions() {
    const router = useRouter();
    const [prescriptions, setPrescriptions] = useState<PatientDietItem[]>([]);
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

    const viewPrescription = (p: PatientDietItem) => {
        router.push(`/patient/diet-chart?id=${encodeURIComponent(p.diet_plan_id)}`);
    };

    const printPrescription = (p: PatientDietItem) => {
        router.push(`/patient/diet-chart?id=${encodeURIComponent(p.diet_plan_id)}&print=true`);
    };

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
                                key={p.diet_plan_id || `${p.created_at}-${index}`}
                                className="p-4 flex items-center justify-between hover:bg-gray-50 transition"
                            >
                                <div>
                                    <div className="flex items-center gap-2 text-gray-900 font-medium">
                                        <Calendar size={16} className="text-green-600" />
                                        <span>{formatDateTime(p.created_at)}</span>
                                    </div>
                                    <p className="mt-1 text-sm text-gray-600">
                                        {p.doctor_name ? <>Prescribed by <strong>{p.doctor_name}</strong></> : "Prescribing doctor not on record"}
                                    </p>
                                    {p.status && p.status.toLowerCase() !== "prescribed" && (
                                        <div className="mt-2 inline-flex rounded-full bg-gray-100 px-2.5 py-0.5 text-xs font-medium capitalize text-gray-600">
                                            {p.status}
                                        </div>
                                    )}
                                </div>

                                <div className="flex gap-2">
                                    <button
                                        onClick={() => viewPrescription(p)}
                                        className="p-2 text-gray-400 hover:text-green-600 hover:bg-green-50 rounded-lg transition"
                                        title="View Details"
                                    >
                                        <Eye size={20} />
                                    </button>
                                    <button
                                        onClick={() => printPrescription(p)}
                                        className="p-2 text-gray-400 hover:text-green-600 hover:bg-green-50 rounded-lg transition"
                                        title="Download PDF"
                                    >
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
