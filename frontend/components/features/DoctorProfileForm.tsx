"use client";

import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import { Save, User as UserIcon, Pencil, X, Phone } from "lucide-react";
import { useAuth } from "@/contexts/AuthContext";
import { BackendReconnectCard } from "@/components/shared/BackendReconnectCard";

export function DoctorProfileForm() {
    const { loading: authLoading, hasBackendToken, role } = useAuth();
    const [profile, setProfile] = useState<{
        name: string;
        gender: string;
        contact_details: string;
    }>({
        name: "",
        gender: "",
        contact_details: "",
    });
    const [loading, setLoading] = useState(true);
    const [saving, setSaving] = useState(false);
    const [isNew, setIsNew] = useState(false);
    const [editing, setEditing] = useState(false);
    const [message, setMessage] = useState<{ type: "success" | "error"; text: string } | null>(null);

    useEffect(() => {
        if (authLoading || !hasBackendToken) {
            if (!authLoading && !hasBackendToken) {
                setLoading(false);
            }
            return;
        }

        if (role !== "doctor") {
            setLoading(false);
            return;
        }

        loadProfile();
        // eslint-disable-next-line react-hooks/exhaustive-deps
    }, [authLoading, hasBackendToken, role]);

    const loadProfile = async () => {
        setLoading(true);
        try {
            const data = await api.getDoctorProfile();
            setProfile({
                name: data.name || "",
                gender: data.gender || "",
                contact_details: data.contact_details || "",
            });
            setIsNew(false);
            setEditing(false);
            setMessage(null);
        } catch (error: any) {
            // 404 means profile doesn't exist yet
            if (error.message && error.message.includes("Profile not found")) {
                setIsNew(true);
                setEditing(true);
                setMessage({ type: "error", text: "Complete your profile to get started." });
            } else {
                setMessage({ type: "error", text: "Failed to load profile." });
            }
        } finally {
            setLoading(false);
        }
    };

    const handleSubmit = async (e: React.FormEvent) => {
        e.preventDefault();
        setSaving(true);
        setMessage(null);

        try {
            const creating = isNew;

            if (creating) {
                await api.createDoctorProfile(profile);
                setIsNew(false);
            } else {
                await api.updateDoctorProfile(profile);
            }
            await loadProfile();
            setMessage({ type: "success", text: creating ? "Profile created successfully!" : "Profile updated successfully!" });
        } catch (error) {
            setMessage({ type: "error", text: "Failed to save profile." });
        } finally {
            setSaving(false);
        }
    };

    const startEditing = () => {
        setEditing(true);
        setMessage(null);
    };

    const cancelEditing = () => {
        if (isNew) {
            setProfile({ name: "", gender: "", contact_details: "" });
        }
        setEditing(false);
        setMessage(null);
    };

    if (!authLoading && role === "doctor" && !hasBackendToken) {
        return <BackendReconnectCard role="doctor" />;
    }

    if (loading) {
        return <div className="p-8 text-center text-gray-500">Loading profile...</div>;
    }

    return (
        <div className="mx-auto max-w-3xl space-y-6">
            <div className="rounded-2xl border border-gray-200 bg-white p-8 shadow-sm">
                <div className="flex flex-wrap items-center justify-between gap-4 border-b border-dashed pb-4">
                    <div className="flex items-center gap-3">
                        <UserIcon className="text-green-600" size={28} />
                        <div>
                            <p className="text-sm uppercase tracking-[0.4em] text-gray-500">Doctor profile</p>
                            <h2 className="text-2xl font-semibold text-gray-900">{profile.name || "Add your name"}</h2>
                        </div>
                    </div>
                    {!editing && (
                        <button
                            onClick={startEditing}
                            className="inline-flex items-center gap-2 rounded-full border border-gray-200 px-4 py-2 text-sm font-medium text-gray-700 hover:border-green-300 hover:text-green-700"
                        >
                            <Pencil size={16} /> {isNew ? "Create profile" : "Edit profile"}
                        </button>
                    )}
                </div>

                {message && (
                    <div className={`mt-4 rounded-xl border px-4 py-3 text-sm ${message.type === "success" ? "border-green-200 bg-green-50 text-green-700" : "border-red-200 bg-red-50 text-red-700"}`}>
                        {message.text}
                    </div>
                )}

                {!editing ? (
                    <div className="mt-6 grid gap-6 md:grid-cols-2">
                        <div>
                            <p className="text-xs uppercase tracking-[0.3em] text-gray-400">Gender</p>
                            <p className="mt-2 text-base font-semibold text-gray-900">{profile.gender || "Add gender"}</p>
                        </div>
                        <div>
                            <p className="text-xs uppercase tracking-[0.3em] text-gray-400">Contact details</p>
                            <p className="mt-2 flex items-start gap-2 text-sm text-gray-700">
                                <Phone size={16} className="mt-0.5 text-green-600" />
                                {profile.contact_details || "Add phone/address"}
                            </p>
                        </div>
                    </div>
                ) : (
                    <form className="mt-6 space-y-6" onSubmit={handleSubmit}>
                        <div>
                            <label className="text-sm font-medium text-gray-700">Full Name</label>
                            <div className="relative mt-1">
                                <UserIcon size={16} className="absolute left-3 top-1/2 -translate-y-1/2 text-gray-400" />
                                <input
                                    type="text"
                                    required
                                    className="w-full rounded-xl border border-gray-200 bg-white px-4 py-2 text-sm focus:border-green-500 focus:outline-none focus:ring-2 focus:ring-green-100"
                                    placeholder="Dr. Aanya Sharma"
                                    value={profile.name}
                                    onChange={(e) => setProfile({ ...profile, name: e.target.value })}
                                />
                            </div>
                        </div>
                        <div>
                            <label className="text-sm font-medium text-gray-700">Gender</label>
                            <select
                                className="mt-1 w-full rounded-xl border border-gray-200 bg-white px-4 py-2 text-sm focus:border-green-500 focus:outline-none focus:ring-2 focus:ring-green-100"
                                value={profile.gender}
                                onChange={(e) => setProfile({ ...profile, gender: e.target.value })}
                            >
                                <option value="">Select</option>
                                <option value="Male">Male</option>
                                <option value="Female">Female</option>
                                <option value="Other">Other</option>
                            </select>
                        </div>
                        <div>
                            <label className="text-sm font-medium text-gray-700">Contact details</label>
                            <textarea
                                className="mt-1 w-full rounded-xl border border-gray-200 bg-white px-4 py-3 text-sm focus:border-green-500 focus:outline-none focus:ring-2 focus:ring-green-100"
                                rows={4}
                                placeholder="Phone, email, clinic address, consultation hours"
                                value={profile.contact_details}
                                onChange={(e) => setProfile({ ...profile, contact_details: e.target.value })}
                            />
                        </div>

                        <div className="flex flex-wrap gap-3">
                            <button
                                type="submit"
                                disabled={saving}
                                className="inline-flex items-center gap-2 rounded-xl bg-green-600 px-4 py-2 text-sm font-semibold text-white transition hover:bg-green-700 disabled:opacity-50"
                            >
                                <Save size={16} /> {saving ? "Saving..." : isNew ? "Create profile" : "Save changes"}
                            </button>
                            {!isNew && (
                                <button
                                    type="button"
                                    onClick={cancelEditing}
                                    className="inline-flex items-center gap-2 rounded-xl border border-gray-200 px-4 py-2 text-sm font-semibold text-gray-600 hover:border-gray-300"
                                >
                                    <X size={16} /> Cancel
                                </button>
                            )}
                        </div>
                    </form>
                )}
            </div>
        </div>
    );
}
