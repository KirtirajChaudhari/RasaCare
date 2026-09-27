"use client";

import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import { formatDate, formatDateTime } from "@/lib/formatDate";
import Link from "next/link";
import { Search, Plus, UserRound, ClipboardList, Info, AlertTriangle } from "lucide-react";
import { CreatePatientModal } from "@/components/features/CreatePatientModal";
import { BackendReconnectCard } from "@/components/shared/BackendReconnectCard";
import { useAuth } from "@/contexts/AuthContext";

interface PatientListProps {
    mode?: "default" | "select-diet";
}

function calculateAge(dob: string | null | undefined): string {
    if (!dob) return "—";
    const birth = new Date(dob);
    if (isNaN(birth.getTime())) return "—";
    const today = new Date();
    let age = today.getFullYear() - birth.getFullYear();
    const m = today.getMonth() - birth.getMonth();
    if (m < 0 || (m === 0 && today.getDate() < birth.getDate())) age--;
    return age > 0 ? String(age) : "—";
}

export function PatientList({ mode = "default" }: PatientListProps) {
    const [patients, setPatients] = useState<any[]>([]);
    const [loading, setLoading] = useState(true);
    const [search, setSearch] = useState("");
    const [isModalOpen, setIsModalOpen] = useState(false);
    const [feedback, setFeedback] = useState<{ type: "success" | "error"; message: string } | null>(null);
    const [profileIncomplete, setProfileIncomplete] = useState(false);
    const { role, loading: authLoading, hasBackendToken } = useAuth();

    useEffect(() => {
        if (typeof window !== "undefined") {
            setProfileIncomplete(!!window.localStorage.getItem("rcDoctorProfileIncomplete"));
        }
    }, []);

    useEffect(() => {
        if (authLoading || !hasBackendToken) return;
        if (role !== "doctor") {
            setLoading(false);
            return;
        }
        loadPatients();
        // eslint-disable-next-line react-hooks/exhaustive-deps
    }, [authLoading, role, hasBackendToken]);

    const loadPatients = async () => {
        if (role !== "doctor" || !hasBackendToken) {
            setLoading(false);
            return;
        }
        try {
            setLoading(true);
            const data = await api.getPatients() as any[];
            setPatients(data);
        } catch (error) {
            setFeedback({ type: "error", message: "Unable to fetch patients. Try again shortly." });
        } finally {
            setLoading(false);
        }
    };

    const handleLinkPatient = async (patientCode: string) => {
        if (role !== "doctor" || !hasBackendToken) {
            setFeedback({
                type: "error",
                message: role === "doctor"
                    ? "Session expired. Please sign in again to link patients."
                    : "Only doctors can link patients.",
            });
            return;
        }
        try {
            await api.linkPatientByCode(patientCode);
            await loadPatients();
            setFeedback({ type: "success", message: `Patient ${patientCode} linked successfully.` });
        } catch (error: any) {
            const message = error?.message || "Unable to link patient.";
            setFeedback({ type: "error", message });
            throw error;
        }
    };

    const filteredPatients = patients.filter((p) =>
        p.name.toLowerCase().includes(search.toLowerCase()) ||
        p.phone.includes(search) ||
        p.patient_code.toLowerCase().includes(search.toLowerCase())
    );

    const hasPatients = filteredPatients.length > 0;

    if (!authLoading && role !== "doctor") {
        return (
            <div className="rounded-xl border border-yellow-200 bg-yellow-50 px-6 py-5 text-yellow-900">
                Please sign in with a doctor account to view and manage patients.
            </div>
        );
    }

    if (!authLoading && role === "doctor" && !hasBackendToken) {
        return <BackendReconnectCard role="doctor" />;
    }

    return (
        <div className="space-y-6">
            {profileIncomplete && mode === "default" && (
                <div className="flex items-start gap-3 rounded-xl border border-amber-200 bg-amber-50 px-4 py-3 text-sm text-amber-900">
                    <AlertTriangle size={18} className="mt-0.5 shrink-0 text-amber-600" />
                    <span className="flex-1">
                        <strong>Your profile is incomplete.</strong> Add your medical qualifications to enable complete clinical PDF generation.
                    </span>
                    <Link
                        href="/doctor/profile"
                        className="shrink-0 rounded-lg bg-amber-600 px-3 py-1 text-xs font-semibold text-white hover:bg-amber-700"
                    >
                        Complete Profile →
                    </Link>
                </div>
            )}
            <div className="flex flex-wrap items-center justify-between gap-3">
                <h1 className="text-2xl font-bold text-gray-900">
                    {mode === "select-diet" ? "Select Patient for Diet" : "Patients"}
                </h1>
                {mode === "default" && (
                    <button
                        onClick={() => setIsModalOpen(true)}
                        className="flex items-center gap-2 px-4 py-2 bg-green-600 text-white rounded-lg hover:bg-green-700 transition"
                    >
                        <Plus size={20} />
                        <span>Add Patient</span>
                    </button>
                )}
            </div>

            {mode === "default" && (
                <div className="rounded-2xl border border-dashed border-green-200 bg-green-50 px-4 py-4 text-sm text-green-900">
                    <p className="flex items-center gap-2">
                        <Info size={16} /> Patients register independently, receive an RC code, and share it with you. Enter that
                        code to link their record before assigning diets.
                    </p>
                </div>
            )}

            {/* Search Bar Block remains same/similar */}
            <div className="bg-white rounded-xl shadow-sm border border-gray-200 overflow-hidden">
                <div className="p-3 sm:p-4 border-b border-gray-100 flex gap-4">
                    <div className="relative flex-1 min-w-0">
                        <Search className="absolute left-3 top-1/2 -translate-y-1/2 text-gray-400" size={20} />
                        <input
                            type="text"
                            placeholder="Search by name, phone, or code..."
                            className="w-full pl-10 pr-4 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-green-500 focus:border-transparent text-sm"
                            value={search}
                            onChange={(e) => setSearch(e.target.value)}
                        />
                    </div>
                </div>

                {loading ? (
                    <div className="p-8 text-center text-gray-500">Loading patients...</div>
                ) : !hasPatients ? (
                    <div className="p-8 text-center text-gray-500">
                        <p>No patients linked yet.</p>
                        <button
                            className="mt-4 inline-flex items-center gap-2 rounded-lg border border-green-600 px-4 py-2 text-sm font-semibold text-green-700"
                            onClick={() => setIsModalOpen(true)}
                        >
                            <Plus size={16} /> Add patient via code
                        </button>
                    </div>
                ) : (
                    <div className="overflow-x-auto">
                        <table className="w-full text-left">
                            <thead className="bg-gray-50 text-gray-600 text-sm font-medium">
                                <tr>
                                    <th className="px-6 py-3">Patient Code</th>
                                    <th className="px-6 py-3">Name</th>
                                    <th className="px-6 py-3">Age/Gender</th>
                                    <th className="px-6 py-3">Prakriti</th>
                                    <th className="px-6 py-3" title="Last profile edit or plan generation">Last updated</th>
                                    <th className="px-6 py-3 text-right">Actions</th>
                                </tr>
                            </thead>
                            <tbody className="divide-y divide-gray-100">
                                {filteredPatients.map((patient) => (
                                    <tr key={patient.id} className="hover:bg-gray-50 transition">
                                        <td className="px-6 py-4 text-sm font-medium text-gray-900">
                                            {patient.patient_code}
                                        </td>
                                        <td className="px-6 py-4">
                                            <div className="font-medium text-gray-900">{patient.name}</div>
                                            <div className="text-xs text-gray-500">{patient.phone}</div>
                                        </td>
                                        <td className="px-6 py-4 text-sm text-gray-600">
                                            {patient.age != null ? patient.age : calculateAge(patient.dob)} / {patient.gender}
                                        </td>
                                        <td className="px-6 py-4 text-sm">
                                            <span className="px-2 py-1 bg-green-100 text-green-700 rounded-full text-xs font-medium">
                                                {patient.prakriti || "N/A"}
                                            </span>
                                        </td>
                                        <td className="px-6 py-4 text-sm text-gray-500">
                                            {formatDateTime(patient.last_visit, "Never")}
                                        </td>
                                        <td className="px-6 py-4 text-right">
                                            <div className="flex justify-end gap-2">
                                                {mode === "select-diet" ? (
                                                    <Link
                                                        href={`/doctor/patient/${patient.id}/diet/new`}
                                                        className="px-3 py-1 bg-green-600 text-white text-sm rounded-md hover:bg-green-700 transition"
                                                    >
                                                        Generate Diet
                                                    </Link>
                                                ) : (
                                                    <>
                                                        <Link
                                                            href={`/doctor/patient/${patient.id}?view=profile`}
                                                            className="p-2 text-gray-400 hover:text-green-600 hover:bg-green-50 rounded-lg transition"
                                                            title="View Profile"
                                                        >
                                                            <UserRound size={18} />
                                                        </Link>
                                                        <Link
                                                            href={`/doctor/patient/${patient.id}?view=prakriti#prakriti-assessment`}
                                                            className="p-2 text-gray-400 hover:text-blue-600 hover:bg-blue-50 rounded-lg transition"
                                                            title="Prakriti Assessment"
                                                        >
                                                            <ClipboardList size={18} />
                                                        </Link>
                                                    </>
                                                )}
                                            </div>
                                        </td>
                                    </tr>
                                ))}
                            </tbody>
                        </table>
                    </div>
                )}
            </div>

            {feedback && (
                <div
                    className={`rounded-xl border px-4 py-3 text-sm ${feedback.type === "success"
                        ? "border-green-200 bg-green-50 text-green-700"
                        : "border-red-200 bg-red-50 text-red-700"
                        }`}
                >
                    {feedback.message}
                </div>
            )}

            <CreatePatientModal
                isOpen={isModalOpen}
                onClose={() => setIsModalOpen(false)}
                onSuccess={handleLinkPatient}
            />
        </div>
    );
}
