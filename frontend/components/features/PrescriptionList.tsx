"use client";

import { useEffect, useState } from "react";
import { api, DoctorPrescriptionItem } from "@/lib/api";
import { formatDate, formatDateTime } from "@/lib/formatDate";
import { FileText, Download, Calendar, Eye, X } from "lucide-react";

export function PrescriptionList() {
    const [prescriptions, setPrescriptions] = useState<DoctorPrescriptionItem[]>([]);
    const [loading, setLoading] = useState(true);
    const [viewPlan, setViewPlan] = useState<DoctorPrescriptionItem | null>(null);
    const [pdfLoading, setPdfLoading] = useState<string | null>(null);

    useEffect(() => {
        const load = async () => {
            try {
                const data = await api.getDoctorPrescriptions();
                setPrescriptions(data);
            } catch {
                setPrescriptions([]);
            } finally {
                setLoading(false);
            }
        };
        load();
    }, []);

    const handlePdf = async (p: DoctorPrescriptionItem) => {
        try {
            setPdfLoading(p.diet_plan_id);
            const res = await api.generateDietPDF({ ...p.meal_plan, patient_id: p.patient_id });
            if (res?.url) window.open(res.url, "_blank");
        } catch (e: any) {
            alert("PDF generation failed: " + (e.message || "Unknown error"));
        } finally {
            setPdfLoading(null);
        }
    };

    return (
        <div className="space-y-6">
            <h1 className="text-2xl font-bold text-gray-900">Prescriptions</h1>

            <div className="bg-white rounded-xl shadow-sm border border-gray-200 overflow-hidden">
                {loading ? (
                    <div className="p-8 text-center text-gray-500">Loading prescriptions...</div>
                ) : prescriptions.length === 0 ? (
                    <div className="p-8 text-center text-gray-500">No prescriptions found.</div>
                ) : (
                    <div className="overflow-x-auto">
                        <table className="w-full text-left">
                            <thead className="bg-gray-50 text-gray-600 text-sm font-medium">
                                <tr>
                                    <th className="px-6 py-3">Date</th>
                                    <th className="px-6 py-3">Patient</th>
                                    <th className="px-6 py-3">Status</th>
                                    <th className="px-6 py-3 text-right">Actions</th>
                                </tr>
                            </thead>
                            <tbody className="divide-y divide-gray-100">
                                {prescriptions.map((p) => (
                                    <tr key={p.diet_plan_id} className="hover:bg-gray-50 transition">
                                        <td className="px-6 py-4 text-sm text-gray-900">
                                            <div className="flex items-center gap-2">
                                                <Calendar size={16} className="text-gray-400" />
                                                {formatDateTime(p.created_at)}
                                            </div>
                                        </td>
                                        <td className="px-6 py-4 text-sm text-gray-600">
                                            {p.patient_name}
                                        </td>
                                        <td className="px-6 py-4 text-sm">
                                            <span className="px-2 py-1 bg-green-100 text-green-700 rounded-full text-xs font-medium capitalize">
                                                {p.status}
                                            </span>
                                        </td>
                                        <td className="px-6 py-4 text-right">
                                            <div className="flex justify-end gap-2">
                                                <button
                                                    onClick={() => setViewPlan(p)}
                                                    className="flex items-center gap-2 px-3 py-1.5 border border-gray-300 text-gray-700 rounded-lg hover:bg-gray-50 text-sm"
                                                >
                                                    <Eye size={16} />
                                                    View
                                                </button>
                                                <button
                                                    onClick={() => handlePdf(p)}
                                                    disabled={pdfLoading === p.diet_plan_id}
                                                    className="flex items-center gap-2 px-3 py-1.5 bg-green-600 text-white rounded-lg hover:bg-green-700 text-sm disabled:opacity-50"
                                                >
                                                    <Download size={16} />
                                                    {pdfLoading === p.diet_plan_id ? "..." : "PDF"}
                                                </button>
                                            </div>
                                        </td>
                                    </tr>
                                ))}
                            </tbody>
                        </table>
                    </div>
                )}
            </div>

            {/* Detail Modal */}
            {viewPlan && (
                <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50 p-4">
                    <div className="bg-white rounded-xl shadow-xl max-w-2xl w-full max-h-[80vh] flex flex-col">
                        <div className="p-4 border-b flex justify-between items-center">
                            <h2 className="text-lg font-semibold text-gray-900">
                                Prescription — {viewPlan.patient_name}
                            </h2>
                            <button onClick={() => setViewPlan(null)} className="text-gray-400 hover:text-gray-600">
                                <X size={20} />
                            </button>
                        </div>
                        <div className="p-4 overflow-y-auto flex-1 text-sm">
                            <p className="text-gray-500 mb-2">
                                Date: {formatDateTime(viewPlan.created_at)} &middot; Status: {viewPlan.status}
                            </p>
                            {viewPlan.meal_plan?.meals ? (
                                <div className="space-y-4">
                                    {Object.entries(viewPlan.meal_plan.meals as Record<string, any>).map(
                                        ([mealType, data]: [string, any]) => (
                                            <div key={mealType}>
                                                <h3 className="font-semibold capitalize text-gray-800">{mealType}</h3>
                                                <ul className="list-disc list-inside text-gray-600">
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
