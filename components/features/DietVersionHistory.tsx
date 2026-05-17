"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { ArrowLeft } from "lucide-react";
import { api } from "@/lib/api";

function PlanStatusBadge({ status }: { status: string }) {
    if (status === "draft")
        return (
            <span className="inline-flex items-center gap-1 text-xs font-semibold px-2.5 py-1 rounded-full bg-amber-100 text-amber-800 border border-amber-300">
                AI Draft — Pending Review
            </span>
        );
    if (status === "prescribed")
        return (
            <span className="inline-flex items-center gap-1 text-xs font-semibold px-2.5 py-1 rounded-full bg-green-100 text-green-800 border border-green-300">
                Prescribed
            </span>
        );
    if (!status) return null;
    return (
        <span className="inline-flex items-center text-xs px-2.5 py-1 rounded-full bg-gray-100 text-gray-600 border border-gray-300">
            {status}
        </span>
    );
}

export function DietVersionHistory({ patientId }: { patientId: string }) {
    const [plans, setPlans] = useState<any[]>([]);
    const [selectedPlanId, setSelectedPlanId] = useState("");
    const [versions, setVersions] = useState<any[]>([]);
    const [versionA, setVersionA] = useState("");
    const [versionB, setVersionB] = useState("");
    const [compareData, setCompareData] = useState<any>(null);
    const [loading, setLoading] = useState(true);
    const [compareLoading, setCompareLoading] = useState(false);

    useEffect(() => {
        const loadPlans = async () => {
            setLoading(true);
            try {
                const data = await api.getPatientDiet(patientId);
                setPlans(data || []);
                if (data?.length) {
                    setSelectedPlanId(data[0].diet_plan_id);
                }
            } catch (error) {
                console.error(error);
            } finally {
                setLoading(false);
            }
        };
        loadPlans();
    }, [patientId]);

    useEffect(() => {
        const loadVersions = async () => {
            if (!selectedPlanId) return;
            try {
                const data = await api.getDietPlanVersions(selectedPlanId);
                const list = data?.versions || [];
                setVersions(list);
                if (list.length >= 2) {
                    setVersionA(list[0].version_number);
                    setVersionB(list[list.length - 1].version_number);
                } else if (list.length === 1) {
                    setVersionA(list[0].version_number);
                    setVersionB(list[0].version_number);
                }
            } catch (error) {
                console.error(error);
            }
        };
        loadVersions();
    }, [selectedPlanId]);

    const runCompare = async () => {
        if (!selectedPlanId || !versionA || !versionB) return;
        setCompareLoading(true);
        try {
            const data = await api.compareDietPlanVersions(selectedPlanId, versionA, versionB);
            setCompareData(data);
        } catch (error) {
            console.error(error);
            alert("Failed to compare versions");
        } finally {
            setCompareLoading(false);
        }
    };

    return (
        <div className="space-y-6">
            <Link href={`/doctor/patient/${patientId}`} className="flex items-center text-gray-500 hover:text-green-600">
                <ArrowLeft size={20} className="mr-2" />
                Back to Patient
            </Link>

            <div>
                <h1 className="text-2xl font-bold text-gray-900">Diet Version History</h1>
                <p className="text-sm text-gray-500">Track AI-generated and clinician-edited versions for follow-up analytics.</p>
            </div>

            {loading ? (
                <div className="bg-white border border-gray-200 rounded-lg p-4 text-gray-600">Loading plans...</div>
            ) : plans.length === 0 ? (
                <div className="bg-white border border-gray-200 rounded-lg p-4 text-gray-600">No diet plans found for this patient.</div>
            ) : (
                <>
                    <div className="bg-white border border-gray-200 rounded-lg p-4 space-y-3">
                        <label className="block text-sm font-medium text-gray-700">Select Diet Plan</label>
                        <select
                            value={selectedPlanId}
                            onChange={(e) => setSelectedPlanId(e.target.value)}
                            className="w-full border border-gray-300 rounded-md px-3 py-2 text-sm"
                        >
                            {plans.map((plan) => (
                                <option key={plan.diet_plan_id} value={plan.diet_plan_id}>
                                    {plan.diet_plan_id} • {new Date(plan.created_at).toLocaleString()} • {plan.status}
                                </option>
                            ))}
                        </select>
                        {(() => {
                            const selected = plans.find((p) => p.diet_plan_id === selectedPlanId);
                            return selected?.status ? <PlanStatusBadge status={selected.status} /> : null;
                        })()}
                    </div>

                    <div className="bg-white border border-gray-200 rounded-lg p-4">
                        <h2 className="text-lg font-semibold text-gray-900 mb-3">Plan Versions</h2>
                        <div className="space-y-2">
                            {versions.map((v) => (
                                <div key={v.id} className="border border-gray-100 rounded p-3 text-sm">
                                    <div className="font-medium text-gray-900">{v.version_number}</div>
                                    <div className="text-gray-600">Created: {new Date(v.created_at).toLocaleString()}</div>
                                    {v.clinical_edit_audit && (
                                        <div className="text-xs text-gray-600 mt-1">
                                            Edited by doctor: {v.clinical_edit_audit.edited_by_doctor_id || "n/a"}
                                        </div>
                                    )}
                                </div>
                            ))}
                        </div>
                    </div>

                    <div className="bg-white border border-gray-200 rounded-lg p-4 space-y-3">
                        <h2 className="text-lg font-semibold text-gray-900">Compare Versions</h2>
                        <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                            <div>
                                <label className="block text-sm font-medium text-gray-700 mb-1">From</label>
                                <select value={versionA} onChange={(e) => setVersionA(e.target.value)} className="w-full border border-gray-300 rounded-md px-3 py-2 text-sm">
                                    {versions.map((v) => (
                                        <option key={v.id} value={v.version_number}>{v.version_number}</option>
                                    ))}
                                </select>
                            </div>
                            <div>
                                <label className="block text-sm font-medium text-gray-700 mb-1">To</label>
                                <select value={versionB} onChange={(e) => setVersionB(e.target.value)} className="w-full border border-gray-300 rounded-md px-3 py-2 text-sm">
                                    {versions.map((v) => (
                                        <option key={v.id} value={v.version_number}>{v.version_number}</option>
                                    ))}
                                </select>
                            </div>
                        </div>
                        <button
                            onClick={runCompare}
                            disabled={compareLoading || !versionA || !versionB}
                            className="px-4 py-2 bg-green-600 text-white rounded-lg hover:bg-green-700 disabled:opacity-50"
                        >
                            {compareLoading ? "Comparing..." : "Compare"}
                        </button>
                    </div>

                    {compareData && (
                        <div className="bg-white border border-gray-200 rounded-lg p-4 space-y-4">
                            <h2 className="text-lg font-semibold text-gray-900">Comparison Result ({compareData.version_a.version_number} → {compareData.version_b.version_number})</h2>
                            {Object.entries(compareData.meal_diff || {}).map(([meal, payload]: any) => (
                                <div key={meal} className="border border-gray-100 rounded p-3">
                                    <div className="font-medium capitalize text-gray-900 mb-2">{meal}</div>
                                    <div className="text-sm text-gray-700">Added: {(payload.added || []).join(", ") || "None"}</div>
                                    <div className="text-sm text-gray-700">Removed: {(payload.removed || []).join(", ") || "None"}</div>
                                </div>
                            ))}
                        </div>
                    )}
                </>
            )}
        </div>
    );
}
