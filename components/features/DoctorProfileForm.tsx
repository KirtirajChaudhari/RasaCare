"use client";

import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import { Save, User as UserIcon, Pencil, X, Phone, GraduationCap, Building2, Mail } from "lucide-react";
import { useAuth } from "@/contexts/AuthContext";
import { BackendReconnectCard } from "@/components/shared/BackendReconnectCard";

type ProfileState = {
    name: string;
    gender: string;
    contact_details: string;
    email: string;
    ug_degree: string;
    pg_degree: string;
    pg_specialisation: string;
    university: string;
    state_of_registration: string;
    registration_number: string;
    clinic_name: string;
    clinic_address: string;
    profile_complete: boolean;
    display_qualification: string;
};

const EMPTY: ProfileState = {
    name: "",
    gender: "",
    contact_details: "",
    email: "",
    ug_degree: "",
    pg_degree: "",
    pg_specialisation: "",
    university: "",
    state_of_registration: "",
    registration_number: "",
    clinic_name: "",
    clinic_address: "",
    profile_complete: false,
    display_qualification: "",
};

const UG_DEGREES = ["BAMS", "BUMS", "BHMS", "BNYS", "BSMS", "Other"];
const PG_DEGREES = ["None", "MD (Ayu)", "MS (Ayu)", "PhD", "PG Diploma", "Other"];

const INDIAN_STATES = [
    "Andhra Pradesh", "Arunachal Pradesh", "Assam", "Bihar", "Chhattisgarh",
    "Goa", "Gujarat", "Haryana", "Himachal Pradesh", "Jharkhand", "Karnataka",
    "Kerala", "Madhya Pradesh", "Maharashtra", "Manipur", "Meghalaya", "Mizoram",
    "Nagaland", "Odisha", "Punjab", "Rajasthan", "Sikkim", "Tamil Nadu", "Telangana",
    "Tripura", "Uttar Pradesh", "Uttarakhand", "West Bengal",
    "Andaman & Nicobar Islands", "Chandigarh", "Dadra & Nagar Haveli", "Daman & Diu",
    "Delhi", "Jammu & Kashmir", "Ladakh", "Lakshadweep", "Puducherry",
];

function Field({ label, children }: { label: string; children: React.ReactNode }) {
    return (
        <div>
            <label className="text-sm font-medium text-gray-700">{label}</label>
            <div className="mt-1">{children}</div>
        </div>
    );
}

function inputCls(extra = "") {
    return `w-full rounded-xl border border-gray-200 bg-white px-4 py-2 text-sm focus:border-green-500 focus:outline-none focus:ring-2 focus:ring-green-100 ${extra}`;
}

export function DoctorProfileForm() {
    const { loading: authLoading, hasBackendToken, role } = useAuth();
    const [profile, setProfile] = useState<ProfileState>(EMPTY);
    const [loading, setLoading] = useState(true);
    const [saving, setSaving] = useState(false);
    const [isNew, setIsNew] = useState(false);
    const [editing, setEditing] = useState(false);
    const [message, setMessage] = useState<{ type: "success" | "error"; text: string } | null>(null);

    useEffect(() => {
        if (authLoading || !hasBackendToken) {
            if (!authLoading && !hasBackendToken) setLoading(false);
            return;
        }
        if (role !== "doctor") { setLoading(false); return; }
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
                email: data.email || "",
                ug_degree: data.ug_degree || "",
                pg_degree: data.pg_degree || "",
                pg_specialisation: data.pg_specialisation || "",
                university: data.university || "",
                state_of_registration: data.state_of_registration || "",
                registration_number: data.registration_number || "",
                clinic_name: data.clinic_name || "",
                clinic_address: data.clinic_address || "",
                profile_complete: data.profile_complete ?? false,
                display_qualification: data.display_qualification || "",
            });
            setIsNew(false);
            setEditing(false);
            setMessage(null);
            if (typeof window !== "undefined") {
                if (data.profile_complete) {
                    window.localStorage.removeItem("rcDoctorProfileIncomplete");
                } else {
                    window.localStorage.setItem("rcDoctorProfileIncomplete", "1");
                }
            }
        } catch (error: any) {
            if (error.message?.includes("Profile not found")) {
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

    const set = (field: keyof ProfileState) => (e: React.ChangeEvent<HTMLInputElement | HTMLSelectElement | HTMLTextAreaElement>) =>
        setProfile((p) => ({ ...p, [field]: e.target.value }));

    const handleSubmit = async (e: React.FormEvent) => {
        e.preventDefault();
        setSaving(true);
        setMessage(null);
        try {
            const payload = {
                name: profile.name,
                gender: profile.gender || undefined,
                contact_details: profile.contact_details || undefined,
                ug_degree: profile.ug_degree || undefined,
                pg_degree: profile.pg_degree || undefined,
                pg_specialisation: profile.pg_specialisation || undefined,
                university: profile.university || undefined,
                state_of_registration: profile.state_of_registration || undefined,
                registration_number: profile.registration_number || undefined,
                clinic_name: profile.clinic_name || undefined,
                clinic_address: profile.clinic_address || undefined,
            };
            if (isNew) {
                await api.createDoctorProfile(payload as any);
                setIsNew(false);
            } else {
                await api.updateDoctorProfile(payload);
            }
            await loadProfile();
            setMessage({ type: "success", text: isNew ? "Profile created successfully!" : "Profile updated successfully!" });
        } catch {
            setMessage({ type: "error", text: "Failed to save profile." });
        } finally {
            setSaving(false);
        }
    };

    const startEditing = () => { setEditing(true); setMessage(null); };
    const cancelEditing = () => {
        if (isNew) setProfile(EMPTY);
        setEditing(false);
        setMessage(null);
    };

    if (!authLoading && role === "doctor" && !hasBackendToken) return <BackendReconnectCard role="doctor" />;
    if (loading) return <div className="p-8 text-center text-gray-500">Loading profile...</div>;

    return (
        <div className="mx-auto max-w-3xl space-y-6">
            {/* Header card */}
            <div className="rounded-2xl border border-gray-200 bg-white p-8 shadow-sm">
                <div className="flex flex-wrap items-center justify-between gap-4 border-b border-dashed pb-4">
                    <div className="flex items-center gap-3">
                        <UserIcon className="text-green-600" size={28} />
                        <div>
                            <p className="text-sm uppercase tracking-[0.4em] text-gray-500">Doctor profile</p>
                            <h2 className="text-2xl font-semibold text-gray-900">{profile.name || "Add your name"}</h2>
                            {profile.display_qualification && (
                                <p className="text-sm text-gray-500">{profile.display_qualification}</p>
                            )}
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

                {!profile.profile_complete && !editing && (
                    <div className="mt-4 rounded-xl border border-amber-200 bg-amber-50 px-4 py-3 text-sm text-amber-800">
                        Your medical qualifications are incomplete. Clinical PDFs will show limited information until you add your degree and registration number.
                    </div>
                )}

                {message && (
                    <div className={`mt-4 rounded-xl border px-4 py-3 text-sm ${message.type === "success" ? "border-green-200 bg-green-50 text-green-700" : "border-red-200 bg-red-50 text-red-700"}`}>
                        {message.text}
                    </div>
                )}

                {!editing ? (
                    /* View mode */
                    <div className="mt-6 space-y-6">
                        {/* Contact */}
                        <section>
                            <p className="mb-3 text-xs font-semibold uppercase tracking-[0.3em] text-gray-400">Contact</p>
                            <div className="grid gap-4 md:grid-cols-2">
                                <div>
                                    <p className="text-xs text-gray-400">Gender</p>
                                    <p className="mt-1 text-sm font-medium text-gray-900">{profile.gender || "—"}</p>
                                </div>
                                <div>
                                    <p className="text-xs text-gray-400 flex items-center gap-1"><Mail size={12} /> Email (login)</p>
                                    <p className="mt-1 text-sm font-medium text-gray-900">{profile.email || "—"}</p>
                                </div>
                                <div className="md:col-span-2">
                                    <p className="text-xs text-gray-400 flex items-center gap-1"><Phone size={12} /> Contact details</p>
                                    <p className="mt-1 text-sm text-gray-700 whitespace-pre-line">{profile.contact_details || "—"}</p>
                                </div>
                            </div>
                        </section>

                        {/* Qualifications */}
                        <section>
                            <p className="mb-3 text-xs font-semibold uppercase tracking-[0.3em] text-gray-400 flex items-center gap-1"><GraduationCap size={13} /> Medical Qualifications</p>
                            <div className="grid gap-4 md:grid-cols-2">
                                <div>
                                    <p className="text-xs text-gray-400">UG Degree</p>
                                    <p className="mt-1 text-sm font-medium text-gray-900">{profile.ug_degree || "—"}</p>
                                </div>
                                <div>
                                    <p className="text-xs text-gray-400">PG Degree</p>
                                    <p className="mt-1 text-sm font-medium text-gray-900">{profile.pg_degree && profile.pg_degree !== "None" ? `${profile.pg_degree}${profile.pg_specialisation ? ` (${profile.pg_specialisation})` : ""}` : "—"}</p>
                                </div>
                                <div>
                                    <p className="text-xs text-gray-400">University</p>
                                    <p className="mt-1 text-sm font-medium text-gray-900">{profile.university || "—"}</p>
                                </div>
                                <div>
                                    <p className="text-xs text-gray-400">State of Registration</p>
                                    <p className="mt-1 text-sm font-medium text-gray-900">{profile.state_of_registration || "—"}</p>
                                </div>
                                <div className="md:col-span-2">
                                    <p className="text-xs text-gray-400">Registration Number</p>
                                    <p className="mt-1 text-sm font-medium text-gray-900">{profile.registration_number || "—"}</p>
                                </div>
                            </div>
                        </section>

                        {/* Clinic */}
                        <section>
                            <p className="mb-3 text-xs font-semibold uppercase tracking-[0.3em] text-gray-400 flex items-center gap-1"><Building2 size={13} /> Clinic Information</p>
                            <div className="grid gap-4 md:grid-cols-2">
                                <div>
                                    <p className="text-xs text-gray-400">Clinic Name</p>
                                    <p className="mt-1 text-sm font-medium text-gray-900">{profile.clinic_name || "—"}</p>
                                </div>
                                <div className="md:col-span-2">
                                    <p className="text-xs text-gray-400">Clinic Address</p>
                                    <p className="mt-1 text-sm text-gray-700 whitespace-pre-line">{profile.clinic_address || "—"}</p>
                                </div>
                            </div>
                        </section>
                    </div>
                ) : (
                    /* Edit mode */
                    <form className="mt-6 space-y-8" onSubmit={handleSubmit}>
                        {/* Personal */}
                        <section>
                            <p className="mb-4 text-xs font-semibold uppercase tracking-[0.3em] text-gray-400 flex items-center gap-1"><UserIcon size={13} /> Personal Details</p>
                            <div className="grid gap-4 md:grid-cols-2">
                                <div className="md:col-span-2">
                                    <Field label="Full Name *">
                                        <div className="relative">
                                            <UserIcon size={16} className="absolute left-3 top-1/2 -translate-y-1/2 text-gray-400" />
                                            <input
                                                type="text"
                                                required
                                                className={inputCls("pl-9")}
                                                placeholder="Dr. Aanya Sharma"
                                                value={profile.name}
                                                onChange={set("name")}
                                            />
                                        </div>
                                    </Field>
                                </div>
                                <Field label="Gender">
                                    <select className={inputCls()} value={profile.gender} onChange={set("gender")}>
                                        <option value="">Select</option>
                                        <option>Male</option>
                                        <option>Female</option>
                                        <option>Other</option>
                                    </select>
                                </Field>
                                <div>
                                    <label className="text-sm font-medium text-gray-700">Email (login — read only)</label>
                                    <div className="relative mt-1">
                                        <Mail size={16} className="absolute left-3 top-1/2 -translate-y-1/2 text-gray-400" />
                                        <input
                                            type="text"
                                            readOnly
                                            className={inputCls("pl-9 bg-gray-50 text-gray-500 cursor-not-allowed")}
                                            value={profile.email}
                                        />
                                    </div>
                                </div>
                                <div className="md:col-span-2">
                                    <Field label="Contact Details">
                                        <textarea
                                            className={inputCls("py-3")}
                                            rows={3}
                                            placeholder="Phone number, clinic phone, consultation hours…"
                                            value={profile.contact_details}
                                            onChange={set("contact_details")}
                                        />
                                    </Field>
                                </div>
                            </div>
                        </section>

                        {/* Qualifications */}
                        <section>
                            <p className="mb-4 text-xs font-semibold uppercase tracking-[0.3em] text-gray-400 flex items-center gap-1"><GraduationCap size={13} /> Medical Qualifications</p>
                            <div className="grid gap-4 md:grid-cols-2">
                                <Field label="UG Degree *">
                                    <select className={inputCls()} value={profile.ug_degree} onChange={set("ug_degree")}>
                                        <option value="">Select degree</option>
                                        {UG_DEGREES.map((d) => <option key={d}>{d}</option>)}
                                    </select>
                                </Field>
                                <Field label="PG Degree">
                                    <select className={inputCls()} value={profile.pg_degree} onChange={set("pg_degree")}>
                                        <option value="">Select degree</option>
                                        {PG_DEGREES.map((d) => <option key={d}>{d}</option>)}
                                    </select>
                                </Field>
                                {profile.pg_degree && profile.pg_degree !== "None" && (
                                    <div className="md:col-span-2">
                                        <Field label="PG Specialisation">
                                            <input
                                                type="text"
                                                className={inputCls()}
                                                placeholder="e.g. Kayachikitsa, Panchakarma"
                                                value={profile.pg_specialisation}
                                                onChange={set("pg_specialisation")}
                                            />
                                        </Field>
                                    </div>
                                )}
                                <div className="md:col-span-2">
                                    <Field label="University / College">
                                        <input
                                            type="text"
                                            className={inputCls()}
                                            placeholder="e.g. Tilak Ayurved Mahavidyalaya, Pune"
                                            value={profile.university}
                                            onChange={set("university")}
                                        />
                                    </Field>
                                </div>
                                <Field label="State of Registration">
                                    <select className={inputCls()} value={profile.state_of_registration} onChange={set("state_of_registration")}>
                                        <option value="">Select state</option>
                                        {INDIAN_STATES.map((s) => <option key={s}>{s}</option>)}
                                    </select>
                                </Field>
                                <Field label="Registration Number *">
                                    <input
                                        type="text"
                                        className={inputCls()}
                                        placeholder="e.g. MH-2019-12345"
                                        value={profile.registration_number}
                                        onChange={set("registration_number")}
                                    />
                                </Field>
                            </div>
                        </section>

                        {/* Clinic */}
                        <section>
                            <p className="mb-4 text-xs font-semibold uppercase tracking-[0.3em] text-gray-400 flex items-center gap-1"><Building2 size={13} /> Clinic Information</p>
                            <div className="grid gap-4 md:grid-cols-2">
                                <div className="md:col-span-2">
                                    <Field label="Clinic Name">
                                        <input
                                            type="text"
                                            className={inputCls()}
                                            placeholder="e.g. Shree Arogyam Ayurved Healthcare"
                                            value={profile.clinic_name}
                                            onChange={set("clinic_name")}
                                        />
                                    </Field>
                                </div>
                                <div className="md:col-span-2">
                                    <Field label="Clinic Address">
                                        <textarea
                                            className={inputCls("py-3")}
                                            rows={3}
                                            placeholder="Street, City, State — PIN"
                                            value={profile.clinic_address}
                                            onChange={set("clinic_address")}
                                        />
                                    </Field>
                                </div>
                            </div>
                        </section>

                        <div className="flex flex-wrap gap-3 pt-2">
                            <button
                                type="submit"
                                disabled={saving}
                                className="inline-flex items-center gap-2 rounded-xl bg-green-600 px-5 py-2 text-sm font-semibold text-white transition hover:bg-green-700 disabled:opacity-50"
                            >
                                <Save size={16} /> {saving ? "Saving…" : isNew ? "Create profile" : "Save changes"}
                            </button>
                            {!isNew && (
                                <button
                                    type="button"
                                    onClick={cancelEditing}
                                    className="inline-flex items-center gap-2 rounded-xl border border-gray-200 px-5 py-2 text-sm font-semibold text-gray-600 hover:border-gray-300"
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
