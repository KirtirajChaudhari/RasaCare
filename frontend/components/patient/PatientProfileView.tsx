"use client";

import { useEffect, useState } from "react";
import { useAuth } from "@/contexts/AuthContext";
import { api } from "@/lib/api";
import { Mail, Phone, Calendar, Hash, Save, Pencil, X } from "lucide-react";
import { BackendReconnectCard } from "@/components/shared/BackendReconnectCard";

interface PatientProfileState {
    name: string;
    phone: string;
    patient_code: string;
    dob: string;
    gender: string;
    age: string;
}

const emptyProfile: PatientProfileState = {
    name: "",
    phone: "",
    patient_code: "",
    dob: "",
    gender: "",
    age: "",
};

const calculateAge = (dob?: string) => {
    if (!dob) return null;
    const birthDate = new Date(dob);
    if (Number.isNaN(birthDate.getTime())) return null;
    const today = new Date();
    return today.getFullYear() - birthDate.getFullYear() -
        (today < new Date(new Date(birthDate).setFullYear(today.getFullYear())) ? 1 : 0);
};

export function PatientProfileView() {
    const { user, patientCode, loading: authLoading, hasBackendToken, role } = useAuth();
    const [loading, setLoading] = useState(true);
    const [saving, setSaving] = useState(false);
    const [editing, setEditing] = useState(false);
    const [message, setMessage] = useState<{ type: "success" | "error"; text: string } | null>(null);
    const [profile, setProfile] = useState<PatientProfileState>(emptyProfile);
    const [form, setForm] = useState<PatientProfileState>(emptyProfile);

    useEffect(() => {
        if (authLoading || !hasBackendToken) {
            if (!authLoading && !hasBackendToken) {
                setLoading(false);
            }
            return;
        }

        if (role !== "patient") {
            setMessage({ type: "error", text: "Only patient accounts can view this profile." });
            setLoading(false);
            return;
        }

        loadProfile();
        // eslint-disable-next-line react-hooks/exhaustive-deps
    }, [authLoading, hasBackendToken, role]);

    const loadProfile = async () => {
        setLoading(true);
        try {
            const data = await api.getMyProfile();
            const dob = (data as any).dateOfBirth || data.dob || user?.user_metadata?.dob || "";
            const mapped: PatientProfileState = {
                name: data.name || user?.user_metadata?.full_name || "",
                phone: data.phone || user?.user_metadata?.phone || "",
                patient_code: data.patient_code || patientCode || user?.user_metadata?.patient_code || "",
                dob,
                gender: data.gender || "",
                age: data.age ? String(data.age) : "",
            };
            setProfile(mapped);
            setForm(mapped);
            setEditing(false);
        } catch (error: any) {
            const msg = error?.message || "Failed to load profile.";
            setMessage({ type: "error", text: msg });
        } finally {
            setLoading(false);
        }
    };

    const handleSave = async (e: React.FormEvent) => {
        e.preventDefault();
        setSaving(true);
        setMessage(null);

        try {
            await api.syncPatientProfile({
                name: form.name.trim(),
                phone: form.phone.trim(),
                patient_code: form.patient_code.trim().toUpperCase(),
                dob: form.dob || undefined,
                gender: form.gender || undefined,
                age: form.age ? Number(form.age) : undefined,
            });
            await loadProfile();
            setMessage({ type: "success", text: "Profile saved successfully." });
        } catch (error: any) {
            const msg = error?.message || "Failed to save profile.";
            setMessage({ type: "error", text: msg });
        } finally {
            setSaving(false);
        }
    };

    const startEditing = () => {
        setForm(profile);
        setEditing(true);
        setMessage(null);
    };

    const cancelEditing = () => {
        setForm(profile);
        setEditing(false);
        setMessage(null);
    };

    if (!authLoading && role !== "patient") {
        return (
            <div className="rounded-2xl border border-yellow-200 bg-yellow-50 p-6 text-sm text-yellow-900">
                Please sign in with a patient account to view this profile.
            </div>
        );
    }

    if (!authLoading && role === "patient" && !hasBackendToken) {
        return <BackendReconnectCard role="patient" />;
    }

    if (loading) {
        return <div className="p-8 text-center text-gray-500">Loading profile...</div>;
    }

    const age = calculateAge(profile.dob);

    return (
        <div className="space-y-6">
            <div className="flex items-center justify-between">
                <div>
                    <p className="text-sm uppercase tracking-[0.4em] text-green-600">Patient dashboard</p>
                    <h1 className="text-3xl font-semibold text-gray-900">My Profile</h1>
                </div>
                {!editing && (
                    <button
                        onClick={startEditing}
                        className="inline-flex items-center gap-2 rounded-full border border-gray-200 bg-white px-4 py-2 text-sm font-medium text-gray-700 hover:border-green-300 hover:text-green-700"
                    >
                        <Pencil size={16} /> Edit profile
                    </button>
                )}
            </div>

            <div className="space-y-4 rounded-2xl border border-gray-200 bg-white/80 p-6 shadow-sm">
                <div className="flex flex-wrap items-center justify-between gap-4 border-b border-dashed pb-4">
                    <div className="flex items-center gap-4">
                        <div className="flex h-16 w-16 items-center justify-center rounded-2xl bg-green-100 text-2xl font-semibold text-green-700">
                            {(profile.name || "P").charAt(0).toUpperCase()}
                        </div>
                        <div>
                            <p className="text-sm text-gray-500">Patient Code</p>
                            <p className="flex items-center gap-2 text-lg font-semibold text-gray-900">
                                <Hash size={16} className="text-green-600" />
                                {profile.patient_code || patientCode || "Assigning soon"}
                            </p>
                        </div>
                    </div>
                    <div className="text-right">
                        <p className="text-sm text-gray-500">Signed in</p>
                        <p className="text-base font-medium text-gray-900">{user?.email || "--"}</p>
                    </div>
                </div>

                {!editing ? (
                    <div className="grid gap-6 md:grid-cols-2">
                        <div>
                            <p className="text-xs uppercase tracking-[0.3em] text-gray-400">Contact</p>
                            <div className="mt-2 space-y-2 text-sm text-gray-700">
                                <p className="flex items-center gap-2">
                                    <Phone size={16} className="text-green-600" />
                                    {profile.phone || "Add phone"}
                                </p>
                                <p className="flex items-center gap-2">
                                    <Mail size={16} className="text-green-600" />
                                    {user?.email || "--"}
                                </p>
                            </div>
                        </div>
                        <div className="grid gap-3 text-sm text-gray-700 md:grid-cols-2">
                            <div>
                                <p className="text-xs uppercase tracking-[0.3em] text-gray-400">Full Name</p>
                                <p className="mt-2 text-base font-semibold text-gray-900">{profile.name || "Add name"}</p>
                            </div>
                            <div>
                                <p className="text-xs uppercase tracking-[0.3em] text-gray-400">Gender</p>
                                <p className="mt-2 text-base font-semibold text-gray-900">{profile.gender || "Add gender"}</p>
                            </div>
                            <div>
                                <p className="text-xs uppercase tracking-[0.3em] text-gray-400">Age</p>
                                <p className="mt-2 text-base font-semibold text-gray-900">{age !== null ? `${age} years` : "—"}</p>
                            </div>
                            <div>
                                <p className="text-xs uppercase tracking-[0.3em] text-gray-400">Date of Birth</p>
                                <p className="mt-2 text-base font-semibold text-gray-900">{profile.dob ? new Date(profile.dob).toLocaleDateString() : "Add date"}</p>
                            </div>
                        </div>
                    </div>
                ) : (
                    <form className="space-y-6" onSubmit={handleSave}>
                        <div className="grid gap-6 md:grid-cols-2">
                            <div>
                                <label className="text-sm font-medium text-gray-700">Full Name</label>
                                <input
                                    type="text"
                                    required
                                    className="mt-1 w-full rounded-xl border border-gray-200 bg-white px-4 py-2 text-sm focus:border-green-500 focus:outline-none focus:ring-2 focus:ring-green-100"
                                    value={form.name}
                                    onChange={(e) => setForm({ ...form, name: e.target.value })}
                                />
                            </div>
                            <div>
                                <label className="text-sm font-medium text-gray-700">Phone</label>
                                <div className="relative mt-1">
                                    <Phone size={16} className="absolute left-3 top-1/2 -translate-y-1/2 text-gray-400" />
                                    <input
                                        type="text"
                                        required
                                        className="w-full rounded-xl border border-gray-200 bg-white py-2 pl-9 pr-3 text-sm focus:border-green-500 focus:outline-none focus:ring-2 focus:ring-green-100"
                                        value={form.phone}
                                        onChange={(e) => setForm({ ...form, phone: e.target.value })}
                                    />
                                </div>
                            </div>
                            <div>
                                <label className="text-sm font-medium text-gray-700">Gender</label>
                                <select
                                    className="mt-1 w-full rounded-xl border border-gray-200 bg-white px-4 py-2 text-sm focus:border-green-500 focus:outline-none focus:ring-2 focus:ring-green-100"
                                    value={form.gender}
                                    onChange={(e) => setForm({ ...form, gender: e.target.value })}
                                >
                                    <option value="">Select</option>
                                    <option value="Male">Male</option>
                                    <option value="Female">Female</option>
                                    <option value="Other">Other</option>
                                </select>
                            </div>
                            <div>
                                <label className="text-sm font-medium text-gray-700">Age</label>
                                <input
                                    type="number"
                                    min={0}
                                    className="mt-1 w-full rounded-xl border border-gray-200 bg-white px-4 py-2 text-sm focus:border-green-500 focus:outline-none focus:ring-2 focus:ring-green-100"
                                    value={form.age}
                                    onChange={(e) => setForm({ ...form, age: e.target.value })}
                                />
                            </div>
                            <div>
                                <label className="text-sm font-medium text-gray-700">Date of Birth</label>
                                <div className="relative mt-1">
                                    <Calendar size={16} className="absolute left-3 top-1/2 -translate-y-1/2 text-gray-400" />
                                    <input
                                        type="date"
                                        className="w-full rounded-xl border border-gray-200 bg-white py-2 pl-9 pr-3 text-sm focus:border-green-500 focus:outline-none focus:ring-2 focus:ring-green-100"
                                        value={form.dob}
                                        onChange={(e) => setForm({ ...form, dob: e.target.value })}
                                    />
                                </div>
                            </div>
                        </div>

                        {message && (
                            <div className={`rounded-xl border px-4 py-3 text-sm ${message.type === "success" ? "border-green-200 bg-green-50 text-green-700" : "border-red-200 bg-red-50 text-red-700"}`}>
                                {message.text}
                            </div>
                        )}

                        <div className="flex flex-wrap gap-3">
                            <button
                                type="submit"
                                disabled={saving}
                                className="inline-flex items-center gap-2 rounded-xl bg-green-600 px-4 py-2 text-sm font-semibold text-white transition hover:bg-green-700 disabled:opacity-50"
                            >
                                <Save size={16} /> {saving ? "Saving..." : "Save changes"}
                            </button>
                            <button
                                type="button"
                                onClick={cancelEditing}
                                className="inline-flex items-center gap-2 rounded-xl border border-gray-200 px-4 py-2 text-sm font-semibold text-gray-600 hover:border-gray-300"
                            >
                                <X size={16} /> Cancel
                            </button>
                        </div>
                    </form>
                )}
            </div>
        </div>
    );
}
