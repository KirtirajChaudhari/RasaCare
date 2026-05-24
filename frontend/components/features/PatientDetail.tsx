"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import {
    ArrowLeft, User, Calendar, Activity, Stethoscope,
    ClipboardList, Sparkles, Loader2, AlertCircle, Eye,
    ChevronRight,
} from "lucide-react";
import { api, PatientDietItem } from "@/lib/api";
import { useAuth } from "@/contexts/AuthContext";
import { BackendReconnectCard } from "@/components/shared/BackendReconnectCard";

const PRAKRITI_COLORS: Record<string, string> = {
    Vata:         "bg-blue-100 text-blue-800",
    Pitta:        "bg-orange-100 text-orange-800",
    Kapha:        "bg-green-100 text-green-800",
    "Vata-Pitta": "bg-indigo-100 text-indigo-800",
    "Vata-Kapha": "bg-teal-100 text-teal-800",
    "Pitta-Kapha":"bg-amber-100 text-amber-800",
    Tridosha:     "bg-purple-100 text-purple-800",
};

function Badge({ label, colorClass }: { label: string; colorClass: string }) {
    return (
        <span className={`inline-block px-2.5 py-0.5 rounded-full text-xs font-semibold ${colorClass}`}>
            {label}
        </span>
    );
}

function InfoRow({ icon: Icon, label, value }: { icon: React.ElementType; label: string; value: React.ReactNode }) {
    return (
        <div className="flex items-start gap-3 py-2.5 border-b border-gray-100 last:border-0">
            <Icon size={15} className="text-gray-400 mt-0.5 shrink-0" />
            <div className="min-w-0">
                <p className="text-[11px] font-semibold uppercase tracking-wider text-gray-400">{label}</p>
                <div className="text-sm text-gray-900 font-medium mt-0.5">{value}</div>
            </div>
        </div>
    );
}

export function PatientDetail({ id }: { id: string }) {
    const router = useRouter();
    const { loading: authLoading, hasBackendToken, role } = useAuth();

    const [patient, setPatient]       = useState<any>(null);
    const [history, setHistory]       = useState<PatientDietItem[]>([]);
    const [loadingData, setLoadingData] = useState(true);
    const [generating, setGenerating] = useState(false);
    const [generateError, setGenerateError] = useState<string | null>(null);
    const [generateSuccess, setGenerateSuccess] = useState(false);
    const [jobStatus, setJobStatus] = useState<string | null>(null);

    useEffect(() => {
        if (authLoading || !hasBackendToken) return;
        const load = async () => {
            setLoadingData(true);
            try {
                const [p, h] = await Promise.all([
                    api.getPatient(id),
                    api.getPatientDiet(id),
                ]);
                setPatient(p);
                setHistory(h ?? []);
            } catch (err) {
                console.error("Failed to load patient detail", err);
            } finally {
                setLoadingData(false);
            }
        };
        load();
    }, [id, authLoading, hasBackendToken]);

    const handleGenerate = async () => {
        setGenerating(true);
        setGenerateError(null);
        setGenerateSuccess(false);
        setJobStatus("pending");
        try {
            const { job_id } = await api.generateDietPlan(id);

            // Poll until complete or failed (max ~10 min)
            const maxAttempts = 120;
            for (let i = 0; i < maxAttempts; i++) {
                await new Promise((r) => setTimeout(r, 5000));
                const job = await api.getDietJob(job_id);
                setJobStatus(job.status);
                if (job.status === "complete") {
                    setGenerateSuccess(true);
                    const h = await api.getPatientDiet(id);
                    setHistory(h ?? []);
                    return;
                }
                if (job.status === "failed") {
                    setGenerateError(job.error || "Diet plan generation failed.");
                    return;
                }
            }
            setGenerateError("Generation timed out. Please try again.");
        } catch (err: any) {
            setGenerateError(err.message || "Failed to generate diet plan");
        } finally {
            setGenerating(false);
            setJobStatus(null);
        }
    };

    if (!authLoading && role === "doctor" && !hasBackendToken) {
        return <BackendReconnectCard role="doctor" />;
    }

    if (authLoading || loadingData) {
        return (
            <div className="flex items-center justify-center h-48 text-gray-400 gap-2">
                <Loader2 size={18} className="animate-spin" />
                Loading patient…
            </div>
        );
    }

    if (!patient) {
        return (
            <div className="flex items-center gap-2 text-red-600 bg-red-50 border border-red-200 rounded-xl p-4">
                <AlertCircle size={18} />
                Patient not found.
            </div>
        );
    }

    const prakritiColor = PRAKRITI_COLORS[patient.prakriti] ?? "bg-gray-100 text-gray-700";
    const conditions: string[] = patient.medical_conditions ?? [];

    const calculateAge = (dob: string | null | undefined): string => {
        if (!dob) return "—";
        const birth = new Date(dob);
        if (isNaN(birth.getTime())) return "—";
        const today = new Date();
        let age = today.getFullYear() - birth.getFullYear();
        const m = today.getMonth() - birth.getMonth();
        if (m < 0 || (m === 0 && today.getDate() < birth.getDate())) age--;
        return age > 0 ? String(age) : "—";
    };
    const displayAge = patient.age != null ? String(patient.age) : calculateAge(patient.dob);

    return (
        <div className="space-y-6 max-w-5xl">
            {/* Back nav */}
            <Link
                href="/doctor/dashboard"
                className="inline-flex items-center gap-1.5 text-sm text-gray-500 hover:text-green-700 transition-colors"
            >
                <ArrowLeft size={15} />
                Back to Patients
            </Link>

            {/* Header */}
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
                <div>
                    <h1 className="text-2xl font-bold text-gray-900">{patient.name}</h1>
                    <p className="text-sm text-gray-500 mt-0.5">
                        {patient.patient_code} · {displayAge !== "—" ? `${displayAge} yrs` : "—"} · {patient.gender}
                    </p>
                </div>
                <div className="flex flex-wrap gap-2">
                    <Link
                        href={`/doctor/patient/${id}?view=prakriti`}
                        className="inline-flex items-center gap-1.5 px-3 py-2 text-sm border border-gray-300 text-gray-700 rounded-lg hover:bg-gray-50 transition"
                    >
                        <Activity size={14} />
                        Assess Prakriti
                    </Link>
                    <Link
                        href={`/doctor/patient/${id}/diet/history`}
                        className="inline-flex items-center gap-1.5 px-3 py-2 text-sm border border-gray-300 text-gray-700 rounded-lg hover:bg-gray-50 transition"
                    >
                        <ClipboardList size={14} />
                        Diet History
                    </Link>
                </div>
            </div>

            {/* Two-col layout */}
            <div className="grid grid-cols-1 md:grid-cols-3 gap-5">
                {/* Patient info card */}
                <div className="md:col-span-1 bg-white rounded-xl border border-gray-200 shadow-sm p-5">
                    <h2 className="text-sm font-semibold text-gray-700 mb-3 flex items-center gap-2">
                        <User size={14} className="text-gray-400" />
                        Patient Info
                    </h2>
                    <div className="space-y-0">
                        <InfoRow
                            icon={User}
                            label="Name"
                            value={patient.name}
                        />
                        <InfoRow
                            icon={Calendar}
                            label="Age / Gender"
                            value={`${displayAge !== "—" ? `${displayAge} years` : "—"} · ${patient.gender}`}
                        />
                        <InfoRow
                            icon={ClipboardList}
                            label="Patient Code"
                            value={
                                <span className="font-mono text-green-700 bg-green-50 px-1.5 py-0.5 rounded text-xs">
                                    {patient.patient_code}
                                </span>
                            }
                        />
                        <InfoRow
                            icon={Activity}
                            label="Prakriti"
                            value={
                                patient.prakriti
                                    ? <Badge label={patient.prakriti} colorClass={prakritiColor} />
                                    : <span className="text-gray-400 text-xs">Not assessed</span>
                            }
                        />
                        <InfoRow
                            icon={Stethoscope}
                            label="Vikriti"
                            value={
                                patient.vikriti
                                    ? <Badge label={patient.vikriti} colorClass="bg-amber-100 text-amber-800" />
                                    : <span className="text-gray-400 text-xs">Not set</span>
                            }
                        />
                        <InfoRow
                            icon={AlertCircle}
                            label="Conditions"
                            value={
                                conditions.length > 0 ? (
                                    <div className="flex flex-wrap gap-1 mt-0.5">
                                        {conditions.map((c) => (
                                            <span key={c} className="px-1.5 py-0.5 bg-red-50 text-red-700 border border-red-100 rounded text-[11px] font-medium">
                                                {c}
                                            </span>
                                        ))}
                                    </div>
                                ) : (
                                    <span className="text-gray-400 text-xs">None</span>
                                )
                            }
                        />
                    </div>
                </div>

                {/* Right column */}
                <div className="md:col-span-2 space-y-5">
                    {/* Generate diet card */}
                    <div className="bg-white rounded-xl border border-gray-200 shadow-sm p-5">
                        <h2 className="text-sm font-semibold text-gray-700 mb-1 flex items-center gap-2">
                            <Sparkles size={14} className="text-green-600" />
                            Generate Diet Plan
                        </h2>
                        <p className="text-xs text-gray-500 mb-4">
                            Generates a new Ayurvedic diet plan based on this patient's Prakriti, Vikriti, and active conditions.
                            {!patient.prakriti && (
                                <span className="text-amber-600 font-medium"> Prakriti not yet assessed — results may be generic.</span>
                            )}
                        </p>

                        {generateError && (
                            <div className="mb-3 flex items-start gap-2 text-sm text-red-700 bg-red-50 border border-red-200 rounded-lg px-3 py-2">
                                <AlertCircle size={15} className="shrink-0 mt-0.5" />
                                {generateError}
                            </div>
                        )}
                        {generateSuccess && (
                            <div className="mb-3 text-sm text-green-700 bg-green-50 border border-green-200 rounded-lg px-3 py-2">
                                Diet plan generated successfully. See the history below.
                            </div>
                        )}

                        <div className="flex flex-wrap gap-2">
                            <button
                                onClick={handleGenerate}
                                disabled={generating}
                                className="inline-flex items-center gap-2 px-4 py-2 bg-green-600 text-white text-sm font-semibold rounded-lg hover:bg-green-700 disabled:opacity-60 disabled:cursor-not-allowed transition"
                            >
                                {generating ? (
                                    <>
                                        <Loader2 size={14} className="animate-spin" />
                                        {jobStatus === "running" ? "Running…" : "Queued…"}
                                    </>
                                ) : (
                                    <><Sparkles size={14} /> Generate Diet Plan</>
                                )}
                            </button>
                            <Link
                                href={`/doctor/patient/${id}/diet/new`}
                                className="inline-flex items-center gap-2 px-4 py-2 border border-gray-300 text-gray-700 text-sm font-medium rounded-lg hover:bg-gray-50 transition"
                            >
                                Advanced Editor
                                <ChevronRight size={14} />
                            </Link>
                        </div>
                    </div>

                    {/* Diet history table */}
                    <div className="bg-white rounded-xl border border-gray-200 shadow-sm overflow-hidden">
                        <div className="px-5 py-4 border-b border-gray-100 flex items-center justify-between">
                            <h2 className="text-sm font-semibold text-gray-700 flex items-center gap-2">
                                <ClipboardList size={14} className="text-gray-400" />
                                Diet History
                            </h2>
                            <span className="text-xs text-gray-400">{history.length} plan{history.length !== 1 ? "s" : ""}</span>
                        </div>

                        {history.length === 0 ? (
                            <div className="px-5 py-10 text-center text-sm text-gray-400">
                                No diet plans generated yet.
                            </div>
                        ) : (
                            <table className="w-full text-sm">
                                <thead>
                                    <tr className="text-[11px] font-semibold uppercase tracking-wider text-gray-400 bg-gray-50">
                                        <th className="px-5 py-3 text-left">Date</th>
                                        <th className="px-5 py-3 text-left">Status</th>
                                        <th className="px-5 py-3 text-left">Meals</th>
                                        <th className="px-5 py-3 text-right">Action</th>
                                    </tr>
                                </thead>
                                <tbody className="divide-y divide-gray-100">
                                    {history.map((plan) => {
                                        const mealCount = Array.isArray(plan.meal_plan?.meals)
                                            ? plan.meal_plan.meals.length
                                            : plan.meal_plan
                                            ? Object.keys(plan.meal_plan).length
                                            : "—";
                                        return (
                                            <tr key={plan.diet_plan_id} className="hover:bg-gray-50 transition-colors">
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
                                                    <Link
                                                        href={`/doctor/patient/${id}/diet/history`}
                                                        className="inline-flex items-center gap-1 text-green-700 hover:text-green-800 text-xs font-semibold"
                                                    >
                                                        <Eye size={13} />
                                                        View Diet
                                                    </Link>
                                                </td>
                                            </tr>
                                        );
                                    })}
                                </tbody>
                            </table>
                        )}
                    </div>
                </div>
            </div>
        </div>
    );
}
