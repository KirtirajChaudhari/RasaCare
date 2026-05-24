"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { ArrowLeft, Eye, EyeOff, Loader2, ClipboardList, GitCompare, FileText } from "lucide-react";
import { api } from "@/lib/api";
import { useAuth } from "@/contexts/AuthContext";
import { BackendReconnectCard } from "@/components/shared/BackendReconnectCard";

export function DietVersionHistory({ patientId }: { patientId: string }) {
    const { loading: authLoading, hasBackendToken, role } = useAuth();

    const [plans, setPlans]               = useState<any[]>([]);
    const [loading, setLoading]           = useState(true);
    const [selectedPlanId, setSelectedPlanId] = useState<string | null>(null);
    const [versions, setVersions]         = useState<any[]>([]);
    const [versionsLoading, setVersionsLoading] = useState(false);
    const [versionA, setVersionA]         = useState("");
    const [versionB, setVersionB]         = useState("");
    const [compareData, setCompareData]   = useState<any>(null);
    const [compareLoading, setCompareLoading] = useState(false);
    const [pdfLoading, setPdfLoading]     = useState<string | null>(null);

    useEffect(() => {
        if (authLoading || !hasBackendToken) return;
        const load = async () => {
            setLoading(true);
            try {
                const data = await api.getPatientDiet(patientId);
                setPlans(data ?? []);
            } catch (err) {
                console.error("Failed to load diet history", err);
            } finally {
                setLoading(false);
            }
        };
        load();
    }, [patientId, authLoading, hasBackendToken]);

    useEffect(() => {
        if (!selectedPlanId) return;
        const load = async () => {
            setVersionsLoading(true);
            try {
                const data = await api.getDietPlanVersions(selectedPlanId);
                const list = data?.versions ?? [];
                setVersions(list);
                setVersionA(list[0]?.version_number ?? "");
                setVersionB(list[list.length - 1]?.version_number ?? "");
                setCompareData(null);
            } catch (err) {
                console.error("Failed to load versions", err);
            } finally {
                setVersionsLoading(false);
            }
        };
        load();
    }, [selectedPlanId]);

    const handleViewVersionPdf = async (versionId: string) => {
        setPdfLoading(versionId);
        try {
            const version = versions.find((v) => v.id === versionId);
            if (version?.pdf_url) {
                window.open(version.pdf_url, "_blank");
                return;
            }
            const plan = plans.find((p) => p.diet_plan_id === selectedPlanId);
            const mealPlan = plan?.meal_plan || {};
            const response = await api.generateDietPDF({
                ...mealPlan,
                patient_id: patientId,
                version_id: versionId,
            }) as any;
            const url = response.pdf_url || response.url;
            if (url) window.open(url, "_blank");
        } catch (err) {
            console.error("PDF generation failed", err);
        } finally {
            setPdfLoading(null);
        }
    };

    const runCompare = async () => {
        if (!selectedPlanId || !versionA || !versionB) return;
        setCompareLoading(true);
        try {
            const data = await api.compareDietPlanVersions(selectedPlanId, versionA, versionB);
            setCompareData(data);
        } catch (err) {
            console.error("Compare failed", err);
        } finally {
            setCompareLoading(false);
        }
    };

    if (!authLoading && role === "doctor" && !hasBackendToken) {
        return <BackendReconnectCard role="doctor" />;
    }

    return (
        <div className="space-y-6 max-w-4xl">
            <Link
                href={`/doctor/patient/${patientId}`}
                className="inline-flex items-center gap-1.5 text-sm text-gray-500 hover:text-green-700 transition-colors"
            >
                <ArrowLeft size={15} />
                Back to Patient
            </Link>

            <div>
                <h1 className="text-2xl font-bold text-gray-900 flex items-center gap-2">
                    <ClipboardList size={22} className="text-green-600" />
                    Diet History
                </h1>
                <p className="text-sm text-gray-500 mt-1">All generated diet plans for this patient.</p>
            </div>

            {/* Plans table */}
            <div className="bg-white rounded-xl border border-gray-200 shadow-sm overflow-hidden">
                {authLoading || loading ? (
                    <div className="flex items-center justify-center gap-2 py-12 text-gray-400">
                        <Loader2 size={18} className="animate-spin" />
                        Loading plans…
                    </div>
                ) : plans.length === 0 ? (
                    <div className="py-12 text-center text-sm text-gray-400">
                        No diet plans generated yet for this patient.
                    </div>
                ) : (
                    <table className="w-full text-sm">
                        <thead>
                            <tr className="text-[11px] font-semibold uppercase tracking-wider text-gray-400 bg-gray-50 border-b border-gray-100">
                                <th className="px-5 py-3 text-left">Date</th>
                                <th className="px-5 py-3 text-left">Status</th>
                                <th className="px-5 py-3 text-left">Meals</th>
                                <th className="px-5 py-3 text-right">Action</th>
                            </tr>
                        </thead>
                        <tbody className="divide-y divide-gray-100">
                            {plans.map((plan) => {
                                const mealCount = Array.isArray(plan.meal_plan?.meals)
                                    ? plan.meal_plan.meals.length
                                    : typeof plan.meal_plan === "object" && plan.meal_plan
                                    ? Object.keys(plan.meal_plan).length
                                    : "—";
                                const isExpanded = selectedPlanId === plan.diet_plan_id;
                                return (
                                    <tr
                                        key={plan.diet_plan_id}
                                        className={`transition-colors ${isExpanded ? "bg-green-50" : "hover:bg-gray-50"}`}
                                    >
                                        <td className="px-5 py-3 text-gray-700">
                                            {new Date(plan.created_at).toLocaleDateString("en-IN", {
                                                day: "numeric", month: "short", year: "numeric",
                                            })}
                                        </td>
                                        <td className="px-5 py-3">
                                            <span className={`px-2 py-0.5 rounded-full text-[11px] font-semibold ${
                                                plan.status === "active"
                                                    ? "bg-green-100 text-green-700"
                                                    : "bg-gray-100 text-gray-600"
                                            }`}>
                                                {plan.status ?? "generated"}
                                            </span>
                                        </td>
                                        <td className="px-5 py-3 text-gray-500">
                                            {typeof mealCount === "number" ? `${mealCount} meals` : mealCount}
                                        </td>
                                        <td className="px-5 py-3 text-right">
                                            <button
                                                onClick={() =>
                                                    setSelectedPlanId(isExpanded ? null : plan.diet_plan_id)
                                                }
                                                className="inline-flex items-center gap-1 text-green-700 hover:text-green-800 text-xs font-semibold"
                                            >
                                                {isExpanded
                                                    ? <><EyeOff size={13} /> Hide</>
                                                    : <><Eye size={13} /> View</>
                                                }
                                            </button>
                                        </td>
                                    </tr>
                                );
                            })}
                        </tbody>
                    </table>
                )}
            </div>

            {/* Version detail + compare — only when a plan is selected */}
            {selectedPlanId && (
                <div className="bg-white rounded-xl border border-gray-200 shadow-sm p-5 space-y-5">
                    <h2 className="text-sm font-semibold text-gray-700 flex items-center gap-2">
                        <GitCompare size={14} className="text-gray-400" />
                        Plan Versions
                    </h2>

                    {/* Meal content for the selected plan (BUG 3) */}
                    {(() => {
                        const plan = plans.find((p) => p.diet_plan_id === selectedPlanId);
                        const mp = plan?.meal_plan || {};
                        const meals: [string, any][] = Object.entries(mp).filter(
                            ([, v]) => v && typeof v === "object" && (v as any).items?.length
                        );
                        if (!meals.length) return null;
                        return (
                            <div className="space-y-4">
                                <h3 className="text-xs font-semibold text-gray-500 uppercase tracking-wider">Diet Contents</h3>
                                {meals.map(([slot, meal]: [string, any]) => (
                                    <div key={slot}>
                                        <p className="text-sm font-semibold text-gray-800 capitalize mb-1">{slot}</p>
                                        <table className="w-full text-xs border-collapse">
                                            <thead>
                                                <tr className="bg-gray-50 text-gray-500">
                                                    <th className="text-left px-2 py-1.5 border border-gray-200">Food Item</th>
                                                    <th className="text-left px-2 py-1.5 border border-gray-200">Qty</th>
                                                    <th className="text-left px-2 py-1.5 border border-gray-200">Ayurvedic Basis</th>
                                                    <th className="text-right px-2 py-1.5 border border-gray-200">kcal</th>
                                                </tr>
                                            </thead>
                                            <tbody>
                                                {(meal.items as string[]).map((foodName: string, idx: number) => {
                                                    const score = meal.item_scores?.[idx] || {};
                                                    return (
                                                        <tr key={idx} className="border-b border-gray-100">
                                                            <td className="px-2 py-1.5 border border-gray-200 font-medium text-gray-900">{foodName}</td>
                                                            <td className="px-2 py-1.5 border border-gray-200 text-gray-500">{score.serving_grams ? `${Math.round(score.serving_grams)} g` : "100 g"}</td>
                                                            <td className="px-2 py-1.5 border border-gray-200 text-gray-500">{score.explanation || score.dosha_effect || "—"}</td>
                                                            <td className="px-2 py-1.5 border border-gray-200 text-right text-gray-600">{score.effective_calories ? Math.round(score.effective_calories) : "—"}</td>
                                                        </tr>
                                                    );
                                                })}
                                            </tbody>
                                        </table>
                                        {meal.effective_calories > 0 && (
                                            <p className="text-right text-[11px] text-gray-400 mt-0.5">
                                                Meal total: {Math.round(meal.effective_calories)} kcal
                                            </p>
                                        )}
                                    </div>
                                ))}
                            </div>
                        );
                    })()}

                    {versionsLoading ? (
                        <div className="flex items-center gap-2 py-4 text-gray-400 text-sm">
                            <Loader2 size={14} className="animate-spin" /> Loading versions…
                        </div>
                    ) : versions.length === 0 ? (
                        <p className="text-sm text-gray-400">No version history for this plan.</p>
                    ) : (
                        <>
                            <div className="space-y-2">
                                {versions.map((v, idx) => (
                                    <div key={v.id} className="flex items-start justify-between gap-3 border border-gray-100 rounded-lg px-4 py-3 text-sm">
                                        <div className="min-w-0">
                                            <div className="font-medium text-gray-900">
                                                v{idx + 1}{v.version_number ? ` — ${v.version_number}` : ""}
                                            </div>
                                            <div className="text-gray-500 text-xs mt-0.5">
                                                {new Date(v.created_at).toLocaleString("en-IN", { day: "numeric", month: "short", year: "numeric", hour: "2-digit", minute: "2-digit" })}
                                            </div>
                                            {v.clinical_edit_audit?.edited_by_doctor_id && (
                                                <div className="text-xs text-gray-400 mt-0.5">
                                                    Edited by doctor: {v.clinical_edit_audit.edited_by_doctor_id}
                                                </div>
                                            )}
                                        </div>
                                        <button
                                            onClick={() => handleViewVersionPdf(v.id)}
                                            disabled={pdfLoading === v.id}
                                            className="shrink-0 inline-flex items-center gap-1 px-3 py-1.5 text-xs font-medium text-blue-700 bg-blue-50 border border-blue-200 rounded-md hover:bg-blue-100 transition disabled:opacity-50"
                                        >
                                            {pdfLoading === v.id
                                                ? <Loader2 size={12} className="animate-spin" />
                                                : <FileText size={12} />
                                            }
                                            View PDF
                                        </button>
                                    </div>
                                ))}
                            </div>

                            {versions.length >= 2 && (
                                <div className="space-y-3">
                                    <h3 className="text-xs font-semibold text-gray-500 uppercase tracking-wider">Compare Versions</h3>
                                    <div className="grid grid-cols-2 gap-3">
                                        <div>
                                            <label className="block text-xs text-gray-500 mb-1">From</label>
                                            <select
                                                value={versionA}
                                                onChange={(e) => setVersionA(e.target.value)}
                                                className="w-full border border-gray-200 rounded-lg px-3 py-2 text-sm"
                                            >
                                                {versions.map((v) => (
                                                    <option key={v.id} value={v.version_number}>{v.version_number}</option>
                                                ))}
                                            </select>
                                        </div>
                                        <div>
                                            <label className="block text-xs text-gray-500 mb-1">To</label>
                                            <select
                                                value={versionB}
                                                onChange={(e) => setVersionB(e.target.value)}
                                                className="w-full border border-gray-200 rounded-lg px-3 py-2 text-sm"
                                            >
                                                {versions.map((v) => (
                                                    <option key={v.id} value={v.version_number}>{v.version_number}</option>
                                                ))}
                                            </select>
                                        </div>
                                    </div>
                                    <button
                                        onClick={runCompare}
                                        disabled={compareLoading || !versionA || !versionB}
                                        className="inline-flex items-center gap-2 px-4 py-2 bg-green-600 text-white text-sm font-semibold rounded-lg hover:bg-green-700 disabled:opacity-50 transition"
                                    >
                                        {compareLoading ? <><Loader2 size={14} className="animate-spin" /> Comparing…</> : "Compare"}
                                    </button>

                                    {compareData && (
                                        <div className="space-y-2 pt-2">
                                            <p className="text-xs font-semibold text-gray-500">
                                                {compareData.version_a?.version_number} → {compareData.version_b?.version_number}
                                            </p>
                                            {Object.entries(compareData.meal_diff ?? {}).map(([meal, payload]: any) => (
                                                <div key={meal} className="border border-gray-100 rounded-lg px-4 py-3 text-sm">
                                                    <p className="font-medium text-gray-900 capitalize mb-1">{meal}</p>
                                                    <p className="text-xs text-green-700">Added: {(payload.added ?? []).join(", ") || "None"}</p>
                                                    <p className="text-xs text-red-600">Removed: {(payload.removed ?? []).join(", ") || "None"}</p>
                                                </div>
                                            ))}
                                        </div>
                                    )}
                                </div>
                            )}
                        </>
                    )}
                </div>
            )}
        </div>
    );
}
