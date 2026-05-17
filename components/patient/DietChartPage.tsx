"use client";

import { useEffect, useMemo, useState } from "react";
import { createPortal } from "react-dom";
import { useSearchParams } from "next/navigation";
import { AlertTriangle, Calendar, CheckCircle, ClipboardList, Download, Info, Moon, Sun, Sunrise } from "lucide-react";
import { api, PatientDietItem, PatientSelfProfile } from "@/lib/api";
import { useAuth } from "@/contexts/AuthContext";
import { BackendReconnectCard } from "@/components/shared/BackendReconnectCard";

type MealGroup = {
    key: string;
    label: string;
    time: string;
    items: NormalizedFood[];
};

type NormalizedFood = {
    name: string;
    qualifier?: string;
    dotColor: string;
};

const DEFAULT_MEAL_TIMES: Record<string, string> = {
    breakfast: "08:00 AM",
    lunch: "12:30 PM",
    dinner: "07:30 PM",
};

const MEAL_ORDER = ["breakfast", "lunch", "dinner"];

const formatDate = (value?: string) => {
    if (!value) return "";
    return new Date(value).toLocaleDateString("en-IN", {
        day: "2-digit",
        month: "short",
        year: "numeric",
    });
};

const formatMealLabel = (key: string) =>
    key
        .replace(/[_-]+/g, " ")
        .replace(/\w\S*/g, (word) => word.charAt(0).toUpperCase() + word.slice(1).toLowerCase());

const firstString = (...values: unknown[]) => {
    for (const value of values) {
        if (typeof value === "string" && value.trim()) return value.trim();
    }
    return "";
};

const getFoodName = (item: unknown) => {
    if (typeof item === "string") return item.trim();
    if (item && typeof item === "object") {
        const record = item as Record<string, unknown>;
        return firstString(record.name, record.food, record.text, record.item);
    }
    return "";
};

const normalizeArray = (value: unknown) => {
    if (Array.isArray(value)) return value.map(String);
    if (typeof value === "string") return [value];
    return [];
};

const getDotColor = (item: unknown, score: Record<string, unknown> | undefined) => {
    const source = {
        ...((score || {}) as Record<string, unknown>),
        ...((item && typeof item === "object" ? item : {}) as Record<string, unknown>),
    };
    const virya = String(source.virya || source.potency || "").toLowerCase();
    const guna = normalizeArray(source.guna).join(" ").toLowerCase();

    if (virya === "ushna" || virya.includes("hot")) return "#e8a23e";
    if (guna.includes("laghu") || guna.includes("light")) return "#5b9bd5";
    return "#5cb85c";
};

const dedupeFoods = (items: NormalizedFood[]) =>
    Array.from(new Map(items.map((item) => [item.name.toLowerCase(), item])).values());

const getPractitionerNote = (mealPlan: any) =>
    firstString(
        mealPlan?.notes,
        mealPlan?.doctorNote,
        mealPlan?.doctor_note,
        mealPlan?.instructions,
        mealPlan?.doctor_notes,
        mealPlan?.ayurvedic_analysis?.clinical_edit_audit?.doctor_notes,
        mealPlan?.clinical_edit_audit?.doctor_notes
    );

const getPrakriti = (mealPlan: any) =>
    firstString(
        mealPlan?.prakriti,
        mealPlan?.constitution,
        mealPlan?.doshaType,
        mealPlan?.dosha_type,
        mealPlan?.ayurvedic_analysis?.prakriti
    );

const getDoctorName = (mealPlan: any) =>
    firstString(
        mealPlan?.doctor_name,
        mealPlan?.doctorName,
        mealPlan?.practitioner_name,
        mealPlan?.practitionerName,
        mealPlan?.doctor?.name
    ) || "Your practitioner";

const getCalories = (mealPlan: any, groups: MealGroup[]) => {
    const direct = mealPlan?.calories ?? mealPlan?.totalCalories ?? mealPlan?.kcal ?? mealPlan?.nutritional_summary?.total_daily_calories;
    if (typeof direct === "number" && Number.isFinite(direct)) return Math.round(direct);
    if (typeof direct === "string" && direct.trim() && !Number.isNaN(Number(direct))) return Math.round(Number(direct));

    const meals = mealPlan?.meals || {};
    const sum = groups.reduce((total, group) => {
        const meal = meals[group.key] || {};
        const value = meal.effective_calories ?? meal.calories;
        return total + (typeof value === "number" ? value : Number(value) || 0);
    }, 0);

    return sum > 0 ? Math.round(sum) : null;
};

const normalizeMeals = (mealPlan: any): MealGroup[] => {
    const meals = mealPlan?.meals || {};
    const keys = [
        ...MEAL_ORDER.filter((key) => meals[key]),
        ...Object.keys(meals).filter((key) => !MEAL_ORDER.includes(key)),
    ];

    return keys
        .map((key) => {
            const meal = meals[key] || {};
            const rawItems = Array.isArray(meal.items) ? meal.items : [];
            const scores = Array.isArray(meal.item_scores) ? meal.item_scores : [];
            const normalizedItems = rawItems
                .map((item: unknown, index: number) => {
                    const name = getFoodName(item);
                    if (!name) return null;
                    const score = scores.find((candidate: any) => String(candidate?.name || "").toLowerCase() === name.toLowerCase()) || scores[index];
                    const qualifier = firstString(
                        (item as any)?.preparation,
                        (item as any)?.note,
                        (item as any)?.qualifier,
                        score?.preparation,
                        score?.note,
                        score?.qualifier,
                        score?.explanation,
                        score?.pathya_reason,
                        meal.why_this_meal
                    );

                    return {
                        name,
                        qualifier: qualifier || undefined,
                        dotColor: getDotColor(item, score),
                    };
                })
                .filter(Boolean) as NormalizedFood[];

            return {
                key,
                label: formatMealLabel(meal.type || key),
                time: firstString(meal.time, meal.meal_time, meal.timing) || DEFAULT_MEAL_TIMES[key] || "",
                items: dedupeFoods(normalizedItems),
            };
        })
        .filter((group) => group.items.length > 0);
};

const getMealIcon = (key: string) => {
    if (key === "breakfast") return Sunrise;
    if (key === "dinner") return Moon;
    return Sun;
};

export function DietChartPage() {
    const searchParams = useSearchParams();
    const requestedId = searchParams.get("id");
    const shouldPrint = searchParams.get("print") === "true";
    const { loading: authLoading, hasBackendToken, role } = useAuth();
    const [profile, setProfile] = useState<PatientSelfProfile | null>(null);
    const [prescriptions, setPrescriptions] = useState<PatientDietItem[]>([]);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState<string | null>(null);
    const [mounted, setMounted] = useState(false);
    const [autoPrinted, setAutoPrinted] = useState(false);

    useEffect(() => {
        setMounted(true);
    }, []);

    useEffect(() => {
        if (authLoading || !hasBackendToken || role !== "patient") return;

        const load = async () => {
            try {
                setLoading(true);
                setError(null);
                const me = await api.getMyProfile();
                const items = await api.getPatientDiet(me.id);
                setProfile(me);
                setPrescriptions(items || []);
            } catch (err: any) {
                setError(err?.message || "Failed to load diet chart.");
                setPrescriptions([]);
            } finally {
                setLoading(false);
            }
        };

        load();
    }, [authLoading, hasBackendToken, role]);

    const sortedPrescriptions = useMemo(
        () => [...prescriptions].sort((a, b) => new Date(b.created_at).getTime() - new Date(a.created_at).getTime()),
        [prescriptions]
    );

    const activePrescription = useMemo(() => {
        if (requestedId) {
            return sortedPrescriptions.find((item) => item.diet_plan_id === requestedId) || null;
        }
        return sortedPrescriptions[0] || null;
    }, [requestedId, sortedPrescriptions]);

    const mealPlan = activePrescription?.meal_plan || {};
    const mealGroups = useMemo(() => normalizeMeals(mealPlan), [mealPlan]);
    const prakriti = getPrakriti(mealPlan);
    const calories = getCalories(mealPlan, mealGroups);
    const practitionerNote = getPractitionerNote(mealPlan);
    const doctorName = getDoctorName(mealPlan);
    const prescriptionDate = formatDate(activePrescription?.created_at);
    const planStatus = activePrescription?.status || "";
    const disclaimer =
        (mealPlan?.ayurvedic_analysis?.disclaimer as string | undefined) ||
        (mealPlan?.disclaimer as string | undefined) ||
        null;

    const handlePrintPDF = () => {
        window.print();
    };

    useEffect(() => {
        if (!shouldPrint || autoPrinted || loading || !activePrescription || mealGroups.length === 0) return;
        const timer = window.setTimeout(() => {
            window.print();
            setAutoPrinted(true);
        }, 250);
        return () => window.clearTimeout(timer);
    }, [activePrescription, autoPrinted, loading, mealGroups.length, shouldPrint]);

    if (!authLoading && role !== "patient") {
        return (
            <div className="rounded-2xl border border-yellow-200 bg-yellow-50 p-6 text-sm text-yellow-900">
                Please sign in with a patient account to view your diet chart.
            </div>
        );
    }

    if (!authLoading && role === "patient" && !hasBackendToken) {
        return <BackendReconnectCard role="patient" className="max-w-2xl" />;
    }

    if (loading || authLoading) {
        return <div className="p-8 text-center text-gray-500">Loading diet chart...</div>;
    }

    if (error) {
        return (
            <div className="rounded-xl border border-red-200 bg-red-50 p-6 text-sm text-red-700">
                {error}
            </div>
        );
    }

    if (!activePrescription || mealGroups.length === 0) {
        return (
            <div className="flex min-h-[420px] items-center justify-center rounded-xl border border-gray-200 bg-white p-8 text-center">
                <div>
                    <ClipboardList className="mx-auto mb-3 text-gray-300" size={38} />
                    <p className="text-sm text-gray-500">
                        No diet chart assigned yet. Your practitioner will share one after your assessment.
                    </p>
                </div>
            </div>
        );
    }

    return (
        <div className="space-y-5">
            <div className="flex flex-col gap-4 sm:flex-row sm:items-start sm:justify-between">
                <div>
                    <h1 className="text-[18px] font-medium text-gray-900">My Diet Chart</h1>
                    <p className="mt-1 text-[13px] text-gray-500">
                        Prescribed by {doctorName} &middot; {prescriptionDate}
                    </p>
                </div>
                <button
                    onClick={handlePrintPDF}
                    className="inline-flex items-center justify-center gap-2 rounded-lg bg-[#e07840] px-[14px] py-2 text-xs font-medium text-white shadow-sm transition hover:bg-[#c96531]"
                >
                    <Download size={16} />
                    Download PDF
                </button>
            </div>

            <div className="flex flex-wrap gap-[10px]">
                {prakriti && (
                    <span className="inline-flex items-center rounded-full border border-[#f5c89a] bg-[#fef3e8] px-3 py-1 text-xs font-medium text-[#8c4a18]">
                        Prakriti: {prakriti}
                    </span>
                )}
                {calories && (
                    <span className="inline-flex items-center rounded-full bg-[#f0f7e8] px-3 py-1 text-xs font-medium text-[#3a6b1a]">
                        {calories} kcal/day
                    </span>
                )}
                <span className="inline-flex items-center gap-1 rounded-full bg-gray-100 px-3 py-1 text-xs font-medium text-gray-600">
                    <Calendar size={13} />
                    {prescriptionDate}
                </span>
                {planStatus === "draft" && (
                    <span className="inline-flex items-center gap-1 rounded-full border border-amber-300 bg-amber-100 px-3 py-1 text-xs font-medium text-amber-800">
                        <AlertTriangle size={11} /> AI Draft — Pending Review
                    </span>
                )}
                {planStatus === "prescribed" && (
                    <span className="inline-flex items-center gap-1 rounded-full border border-green-300 bg-green-100 px-3 py-1 text-xs font-medium text-green-800">
                        <CheckCircle size={11} /> Prescribed
                    </span>
                )}
                {planStatus && planStatus !== "draft" && planStatus !== "prescribed" && (
                    <span className="inline-flex items-center rounded-full border border-gray-300 bg-gray-100 px-3 py-1 text-xs font-medium text-gray-600">
                        {planStatus}
                    </span>
                )}
            </div>

            {practitionerNote && (
                <div className="flex gap-3 rounded-lg border border-[#f5c89a] bg-[#fdf6ec] p-4 text-[13px] text-gray-600">
                    <Info className="mt-0.5 flex-shrink-0 text-[#c77a2d]" size={16} />
                    <p>{practitionerNote}</p>
                </div>
            )}

            {disclaimer && (
                <div className="flex gap-3 rounded-lg border border-amber-300 bg-amber-50 p-4 text-[13px]">
                    <AlertTriangle className="mt-0.5 flex-shrink-0 text-amber-600" size={16} />
                    <div>
                        <p className="mb-1 text-[10px] font-semibold uppercase tracking-[0.07em] text-amber-800">Clinical Disclaimer</p>
                        <p className="text-amber-900 leading-relaxed">{disclaimer}</p>
                    </div>
                </div>
            )}

            <div>
                <p className="mb-[10px] text-[10px] font-semibold uppercase tracking-[0.07em] text-gray-500">
                    Meal schedule
                </p>
                <div className="space-y-3">
                    {mealGroups.map((group) => {
                        const MealIcon = getMealIcon(group.key);
                        return (
                            <section key={group.key} className="overflow-hidden rounded-xl border border-gray-200 bg-white shadow-sm">
                                <div className="flex items-center gap-2 border-b border-gray-200 bg-[#f9f9f9] px-4 py-[11px]">
                                    <MealIcon size={17} className="text-green-700" />
                                    <h2 className="text-xs font-medium text-gray-900">{group.label}</h2>
                                    {planStatus === "draft" && (
                                        <span className="text-[10px] font-medium text-amber-700 bg-amber-50 border border-amber-200 px-1.5 py-0.5 rounded">
                                            Pending doctor review
                                        </span>
                                    )}
                                    {group.time && <span className="ml-auto text-xs text-gray-500">{group.time}</span>}
                                </div>
                                <div className="grid grid-cols-[repeat(auto-fill,minmax(130px,1fr))] gap-2 px-4 py-3">
                                    {group.items.map((item) => (
                                        <div key={item.name} className="rounded-lg border border-gray-200 bg-gray-50 px-[10px] py-2">
                                            <div className="flex items-center gap-2">
                                                <span
                                                    className="h-[6px] w-[6px] flex-shrink-0 rounded-full"
                                                    style={{ backgroundColor: item.dotColor }}
                                                />
                                                <span className="text-[13px] font-medium capitalize text-gray-900">{item.name}</span>
                                            </div>
                                            {item.qualifier && (
                                                <p className="mt-0.5 line-clamp-2 text-xs text-gray-500">{item.qualifier}</p>
                                            )}
                                        </div>
                                    ))}
                                </div>
                            </section>
                        );
                    })}
                </div>
            </div>

            {mounted &&
                createPortal(
                    <PrintLayout
                        prescription={activePrescription}
                        profile={profile}
                        mealGroups={mealGroups}
                        prakriti={prakriti}
                        calories={calories}
                        practitionerNote={practitionerNote}
                    />,
                    document.body
                )}
        </div>
    );
}

function PrintLayout({
    prescription,
    profile,
    mealGroups,
    prakriti,
    calories,
    practitionerNote,
}: {
    prescription: PatientDietItem;
    profile: PatientSelfProfile | null;
    mealGroups: MealGroup[];
    prakriti: string;
    calories: number | null;
    practitionerNote: string;
}) {
    const mealPlan = prescription.meal_plan || {};
    const patientName = firstString(mealPlan.patient_name, profile?.name) || "Patient";
    const patientCode = firstString(profile?.patient_code) || "RC-XXXXXX";
    const dob = firstString(profile?.dob);

    return (
        <div
            id="diet-chart-print"
            style={{
                position: "absolute",
                left: "-9999px",
                top: 0,
                width: "210mm",
                background: "#fff",
                color: "#111827",
                padding: "0",
                fontFamily: "Arial, Helvetica, sans-serif",
            }}
        >
            <div className="diet-chart-print-page">
                <div className="diet-chart-print-header">
                    <div className="diet-chart-logo">
                        Rasa<span>Care</span>
                    </div>
                    <div className="diet-chart-print-title">Dietary Prescription</div>
                </div>
                <hr className="diet-chart-rule" />

                <div className="diet-chart-print-info">
                    <div>
                        <p><strong>Patient Name:</strong> {patientName}</p>
                        <p><strong>Patient Code:</strong> {patientCode}</p>
                        {dob && <p><strong>Date of Birth:</strong> {formatDate(dob)}</p>}
                    </div>
                    <div>
                        <p><strong>Prescription Date:</strong> {formatDate(prescription.created_at)}</p>
                        {prakriti && <p><strong>Prakriti:</strong> {prakriti}</p>}
                        {calories && <p><strong>Calories/day:</strong> {calories} kcal</p>}
                    </div>
                </div>

                {practitionerNote && (
                    <p className="diet-chart-note">
                        <strong>Practitioner&apos;s Note:</strong> <em>{practitionerNote}</em>
                    </p>
                )}

                {mealGroups.map((group) => (
                    <section key={group.key} className="diet-chart-print-meal">
                        <h2>{group.label.toUpperCase()}{group.time ? ` — ${group.time}` : ""}</h2>
                        <table>
                            <thead>
                                <tr>
                                    <th>Food</th>
                                    <th>Preparation/Notes</th>
                                </tr>
                            </thead>
                            <tbody>
                                {group.items.map((item) => (
                                    <tr key={item.name}>
                                        <td>{item.name}</td>
                                        <td>{item.qualifier || "—"}</td>
                                    </tr>
                                ))}
                            </tbody>
                        </table>
                    </section>
                ))}

                <footer>Generated by RasaCare &middot; rasacare.com &middot; © 2026 RasaCare</footer>
            </div>
        </div>
    );
}
