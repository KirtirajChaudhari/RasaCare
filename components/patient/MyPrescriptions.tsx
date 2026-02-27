"use client";

import { useEffect, useState } from "react";
import { FileText, Download, Calendar, X, Eye } from "lucide-react";
import { api, PatientDietItem } from "@/lib/api";
import { useAuth } from "@/contexts/AuthContext";
import { BackendReconnectCard } from "@/components/shared/BackendReconnectCard";

export function MyPrescriptions() {
    const [prescriptions, setPrescriptions] = useState<PatientDietItem[]>([]);
    const [loading, setLoading] = useState(true);
    const { loading: authLoading, hasBackendToken, role } = useAuth();
    const [viewPlan, setViewPlan] = useState<PatientDietItem | null>(null);
    const [pdfLoading, setPdfLoading] = useState<string | null>(null);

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

    const handlePdf = async (p: PatientDietItem) => {
        try {
            setPdfLoading(p.diet_plan_id);
            const res = await api.generateDietPDF(p.meal_plan);
            if (res?.url) window.open(res.url, "_blank");
        } catch (e: any) {
            alert("PDF generation failed: " + (e.message || "Unknown error"));
        } finally {
            setPdfLoading(null);
        }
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
                                        <span>Prescribed on {new Date(p.created_at).toLocaleString()}</span>
                                    </div>
                                    <div className="text-sm text-gray-500 mt-1">
                                        Status: <span className="capitalize">{p.status}</span>
                                    </div>
                                </div>

                                <div className="flex gap-2">
                                    <button
                                        onClick={() => setViewPlan(p)}
                                        className="p-2 text-gray-400 hover:text-green-600 hover:bg-green-50 rounded-lg transition"
                                        title="View Details"
                                    >
                                        <Eye size={20} />
                                    </button>
                                    <button
                                        onClick={() => handlePdf(p)}
                                        disabled={pdfLoading === p.diet_plan_id}
                                        className="p-2 text-gray-400 hover:text-green-600 hover:bg-green-50 rounded-lg transition disabled:opacity-50"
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

            {/* Detail Modal */}
            {viewPlan && (
                <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50 p-4">
                    <div className="bg-white rounded-xl shadow-xl max-w-2xl w-full max-h-[80vh] flex flex-col">
                        <div className="p-4 border-b flex justify-between items-center">
                            <h2 className="text-lg font-semibold text-gray-900">Prescription Details</h2>
                            <button onClick={() => setViewPlan(null)} className="text-gray-400 hover:text-gray-600">
                                <X size={20} />
                            </button>
                        </div>
                        <div className="p-4 overflow-y-auto flex-1 text-sm">
                            <p className="text-gray-500 mb-3">
                                Date: {new Date(viewPlan.created_at).toLocaleString()} &middot; Status: {viewPlan.status}
                            </p>
                            {viewPlan.meal_plan?.meals ? (
                                <div className="space-y-4">
                                    {Object.entries(viewPlan.meal_plan.meals as Record<string, any>).map(
                                        ([mealType, data]: [string, any]) => (
                                            <div key={mealType}>
                                                <h3 className="font-semibold capitalize text-gray-800">{mealType}</h3>
                                                <ul className="list-disc list-inside text-gray-600 mt-1">
                                                    {(data?.items || []).map((item: string, i: number) => (
                                                        <li key={i}>{item}</li>
                                                    ))}
                                                </ul>
                                            </div>
                                        )
                                    )}
                                </div>
                            ) : (
                                <pre className="bg-gray-50 p-3 rounded text-xs overflow-auto">
                                    {JSON.stringify(viewPlan.meal_plan, null, 2)}
                                </pre>
                            )}
                        </div>
                    </div>
                </div>
            )}
        </div>
    );
}
