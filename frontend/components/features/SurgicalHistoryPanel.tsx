"use client";

import { useEffect, useState } from "react";
import { api, SurgicalHistory } from "@/lib/api";
import { Plus, Pencil, Trash2, X, Loader2 } from "lucide-react";

/* ── Surgery codes (static fallback) ─────────────────────────────────── */

const SURGERY_GROUPS: Record<string, { code: string; name: string }[]> = {
    "Cardiac": [
        { code: "CABG", name: "Coronary Artery Bypass Grafting" },
        { code: "VALVE_REPLACE", name: "Heart Valve Replacement" },
        { code: "ANGIOPLASTY", name: "Angioplasty / Stent" },
    ],
    "Gastrointestinal": [
        { code: "BARIATRIC_SLEEVE", name: "Sleeve Gastrectomy" },
        { code: "BARIATRIC_BYPASS", name: "Gastric Bypass (Roux-en-Y)" },
        { code: "BARIATRIC_BAND", name: "Lap Band" },
        { code: "CHOLECYSTECTOMY", name: "Gallbladder Removal" },
        { code: "APPENDECTOMY", name: "Appendectomy" },
        { code: "BOWEL_RESECTION", name: "Bowel Resection" },
        { code: "COLOSTOMY", name: "Colostomy" },
    ],
    "Renal / Urological": [
        { code: "KIDNEY_TRANSPLANT", name: "Kidney Transplant" },
        { code: "NEPHRECTOMY", name: "Nephrectomy" },
    ],
    "Orthopaedic": [
        { code: "JOINT_REPLACE_HIP", name: "Total Hip Replacement" },
        { code: "JOINT_REPLACE_KNEE", name: "Total Knee Replacement" },
        { code: "SPINAL_FUSION", name: "Spinal Fusion" },
    ],
    "Other": [
        { code: "THYROIDECTOMY", name: "Thyroidectomy" },
        { code: "OTHER", name: "Other / Unspecified" },
    ],
};

const CODE_TO_NAME_SURG: Record<string, string> = {};
Object.values(SURGERY_GROUPS).flat().forEach((s) => { CODE_TO_NAME_SURG[s.code] = s.name; });

const SURGERY_TYPE_OPTIONS = [
    { value: "major_abdominal", label: "Major Abdominal" },
    { value: "cardiac", label: "Cardiac" },
    { value: "orthopaedic", label: "Orthopaedic" },
    { value: "bariatric", label: "Bariatric" },
    { value: "transplant", label: "Transplant" },
    { value: "minor", label: "Minor" },
    { value: "other", label: "Other" },
];

const STATUS_OPTIONS = ["recovering", "stable", "complications", "resolved"];

const STATUS_STYLES: Record<string, { dot: string; text: string }> = {
    recovering: { dot: "bg-yellow-400", text: "text-yellow-700" },
    stable: { dot: "bg-green-500", text: "text-green-700" },
    complications: { dot: "bg-red-500", text: "text-red-700" },
    resolved: { dot: "bg-blue-500", text: "text-blue-700" },
};

const emptyForm = (): Partial<SurgicalHistory> & { surgery_code: string } => ({
    surgery_code: "",
    surgery_name: "",
    surgery_type: null,
    surgery_date: null,
    months_post_op: null,
    current_status: null,
    complications: null,
    notes: null,
    is_active: true,
});

function monthsToLabel(m: number | null | undefined): string {
    if (m == null) return "";
    if (m < 1) return "< 1 month post-op";
    if (m === 1) return "1 month post-op";
    if (m < 12) return `${m} months post-op`;
    const yrs = Math.floor(m / 12);
    const rem = m % 12;
    return yrs === 1 ? (rem ? `1 yr ${rem} mo post-op` : "1 year post-op") : (rem ? `${yrs} yrs ${rem} mo post-op` : `${yrs} years post-op`);
}

export function SurgicalHistoryPanel({ patientId, readonly = false }: {
    patientId: string;
    readonly?: boolean;
}) {
    const [histories, setHistories] = useState<SurgicalHistory[]>([]);
    const [loading, setLoading] = useState(true);
    const [showAddForm, setShowAddForm] = useState(false);
    const [editingId, setEditingId] = useState<string | null>(null);
    const [formData, setFormData] = useState(emptyForm());
    const [saving, setSaving] = useState(false);
    const [feedback, setFeedback] = useState<{ type: "success" | "error"; message: string } | null>(null);

    useEffect(() => { loadHistories(); }, [patientId]);

    useEffect(() => {
        if (feedback) {
            const t = setTimeout(() => setFeedback(null), 3000);
            return () => clearTimeout(t);
        }
    }, [feedback]);

    const loadHistories = async () => {
        try {
            setLoading(true);
            const data = await api.getSurgicalHistories(patientId);
            setHistories(data);
        } catch (err) {
            console.error("Failed to load surgical histories", err);
        } finally {
            setLoading(false);
        }
    };

    const openAddForm = () => {
        setFormData(emptyForm());
        setEditingId(null);
        setShowAddForm(true);
    };

    const openEditForm = (h: SurgicalHistory) => {
        setFormData({ ...h });
        setEditingId(h.id);
        setShowAddForm(true);
    };

    const closeForm = () => {
        setShowAddForm(false);
        setEditingId(null);
        setFormData(emptyForm());
    };

    const handleCodeChange = (code: string) => {
        setFormData((prev) => ({
            ...prev,
            surgery_code: code,
            surgery_name: CODE_TO_NAME_SURG[code] || code,
        }));
    };

    const handleSave = async () => {
        if (!formData.surgery_code) {
            setFeedback({ type: "error", message: "Please select a surgery." });
            return;
        }
        setSaving(true);
        try {
            const payload: Record<string, unknown> = { ...formData };
            delete payload.id;
            delete payload.patient_id;
            delete payload.created_at;
            delete payload.updated_at;

            if (editingId) {
                await api.updateSurgicalHistory(patientId, editingId, payload as Partial<SurgicalHistory>);
                setFeedback({ type: "success", message: "Surgery record updated." });
            } else {
                await api.addSurgicalHistory(patientId, payload as Partial<SurgicalHistory>);
                setFeedback({ type: "success", message: "Surgery record added." });
            }
            await loadHistories();
            closeForm();
        } catch (err: any) {
            setFeedback({ type: "error", message: err?.message || "Failed to save surgery." });
        } finally {
            setSaving(false);
        }
    };

    const handleDelete = async (historyId: string) => {
        if (!confirm("Remove this surgery record?")) return;
        try {
            await api.deleteSurgicalHistory(patientId, historyId);
            setFeedback({ type: "success", message: "Surgery removed." });
            await loadHistories();
        } catch (err: any) {
            setFeedback({ type: "error", message: err?.message || "Failed to delete." });
        }
    };

    // sort by surgery_date descending
    const sorted = [...histories].sort((a, b) => {
        if (!a.surgery_date) return 1;
        if (!b.surgery_date) return -1;
        return b.surgery_date.localeCompare(a.surgery_date);
    });

    return (
        <div className="bg-white p-6 rounded-xl shadow-sm border border-gray-200">
            {/* Header */}
            <div className="flex items-center justify-between mb-4">
                <div className="flex items-center gap-2">
                    <h2 className="text-lg font-semibold text-gray-800">Surgical History</h2>
                    {histories.length > 0 && (
                        <span className="bg-blue-100 text-blue-800 text-xs rounded-full px-2 py-0.5 font-medium">
                            {histories.length}
                        </span>
                    )}
                </div>
                {!readonly && (
                    <button
                        onClick={openAddForm}
                        className="flex items-center gap-1 px-3 py-1.5 bg-green-600 text-white text-sm rounded-lg hover:bg-green-700 transition"
                    >
                        <Plus size={16} /> Add Surgery
                    </button>
                )}
            </div>

            {/* Feedback */}
            {feedback && (
                <div className={`rounded-xl border px-4 py-3 text-sm mb-4 ${
                    feedback.type === "success"
                        ? "border-green-200 bg-green-50 text-green-700"
                        : "border-red-200 bg-red-50 text-red-700"
                }`}>
                    {feedback.message}
                </div>
            )}

            {/* Add/Edit Form */}
            {showAddForm && (
                <div className="bg-gray-50 rounded-xl border border-gray-200 p-5 mb-4 space-y-4">
                    <div className="flex items-center justify-between">
                        <h3 className="text-sm font-semibold text-gray-700">
                            {editingId ? "Edit Surgery" : "Add Surgery"}
                        </h3>
                        <button onClick={closeForm} className="text-gray-400 hover:text-gray-600">
                            <X size={18} />
                        </button>
                    </div>

                    {/* Surgery select */}
                    <div>
                        <label className="text-xs text-gray-500 uppercase font-semibold block mb-1">Surgery</label>
                        <select
                            value={formData.surgery_code}
                            onChange={(e) => handleCodeChange(e.target.value)}
                            className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-green-500"
                        >
                            <option value="">Select a surgery...</option>
                            {Object.entries(SURGERY_GROUPS).map(([group, surgeries]) => (
                                <optgroup key={group} label={group}>
                                    {surgeries.map((s) => (
                                        <option key={s.code} value={s.code}>{s.name}</option>
                                    ))}
                                </optgroup>
                            ))}
                        </select>
                    </div>

                    {/* Surgery Type */}
                    <div>
                        <label className="text-xs text-gray-500 uppercase font-semibold block mb-1">Surgery Type</label>
                        <div className="flex flex-wrap gap-2">
                            {SURGERY_TYPE_OPTIONS.map((opt) => (
                                <button
                                    key={opt.value}
                                    type="button"
                                    onClick={() => setFormData((prev) => ({ ...prev, surgery_type: opt.value }))}
                                    className={`rounded-full border px-3 py-1 text-xs font-medium transition ${
                                        formData.surgery_type === opt.value
                                            ? "bg-green-600 text-white border-green-600"
                                            : "bg-white text-gray-700 border-gray-300 hover:border-green-400"
                                    }`}
                                >
                                    {opt.label}
                                </button>
                            ))}
                        </div>
                    </div>

                    {/* Date + Months post-op */}
                    <div className="grid grid-cols-2 gap-3">
                        <div>
                            <label className="text-xs text-gray-500 uppercase font-semibold block mb-1">Surgery Date</label>
                            <input
                                type="date"
                                value={formData.surgery_date || ""}
                                onChange={(e) => setFormData((prev) => ({ ...prev, surgery_date: e.target.value || null }))}
                                className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-green-500"
                            />
                        </div>
                        <div>
                            <label className="text-xs text-gray-500 uppercase font-semibold block mb-1">Months Post-Op</label>
                            <input
                                type="number"
                                min="0"
                                value={formData.months_post_op ?? ""}
                                onChange={(e) => setFormData((prev) => ({ ...prev, months_post_op: e.target.value === "" ? null : parseInt(e.target.value) }))}
                                className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-green-500"
                                placeholder="e.g. 6"
                            />
                        </div>
                    </div>

                    {/* Status */}
                    <div>
                        <label className="text-xs text-gray-500 uppercase font-semibold block mb-1">Current Status</label>
                        <div className="flex flex-wrap gap-2">
                            {STATUS_OPTIONS.map((s) => (
                                <button
                                    key={s}
                                    type="button"
                                    onClick={() => setFormData((prev) => ({ ...prev, current_status: s }))}
                                    className={`rounded-full border px-3 py-1 text-xs font-medium transition ${
                                        formData.current_status === s
                                            ? "bg-green-600 text-white border-green-600"
                                            : "bg-white text-gray-700 border-gray-300 hover:border-green-400"
                                    }`}
                                >
                                    {s}
                                </button>
                            ))}
                        </div>
                    </div>

                    {/* Notes */}
                    <div>
                        <label className="text-xs text-gray-500 uppercase font-semibold block mb-1">Notes</label>
                        <textarea
                            rows={2}
                            value={formData.notes || ""}
                            onChange={(e) => setFormData((prev) => ({ ...prev, notes: e.target.value || null }))}
                            className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-green-500"
                            placeholder="Surgical notes, complications..."
                        />
                    </div>

                    {/* Actions */}
                    <div className="flex justify-end gap-2 pt-2">
                        <button
                            onClick={closeForm}
                            className="px-4 py-2 border border-gray-300 text-gray-700 text-sm rounded-lg hover:bg-gray-50 transition"
                        >
                            Cancel
                        </button>
                        <button
                            onClick={handleSave}
                            disabled={saving}
                            className="flex items-center gap-1 px-4 py-2 bg-green-600 text-white text-sm rounded-lg hover:bg-green-700 disabled:opacity-60 transition"
                        >
                            {saving && <Loader2 size={14} className="animate-spin" />}
                            {saving ? "Saving..." : editingId ? "Update" : "Save"}
                        </button>
                    </div>
                </div>
            )}

            {/* Loading */}
            {loading && <p className="text-sm text-gray-500">Loading surgical history...</p>}

            {/* Empty state */}
            {!loading && histories.length === 0 && !showAddForm && (
                <div className="border border-dashed border-gray-300 rounded-xl p-6 text-center text-gray-500 text-sm">
                    No surgeries recorded.
                </div>
            )}

            {/* Timeline list */}
            {sorted.length > 0 && (
                <div className="relative pl-6">
                    {/* Timeline bar */}
                    <div className="absolute left-2 top-2 bottom-2 w-px bg-gray-200" />

                    <div className="space-y-4">
                        {sorted.map((h) => {
                            const statusStyle = STATUS_STYLES[h.current_status || ""] || { dot: "bg-gray-400", text: "text-gray-600" };
                            return (
                                <div key={h.id} className="relative">
                                    {/* Timeline dot */}
                                    <div className={`absolute -left-4 top-2 w-3 h-3 rounded-full ring-2 ring-white ${statusStyle.dot}`} />

                                    <div className="bg-gray-50 rounded-xl p-4 border border-gray-200">
                                        {/* Row 1 */}
                                        <div className="flex items-center justify-between">
                                            <div className="flex items-center gap-2 flex-wrap">
                                                <span className="font-semibold text-gray-800">{h.surgery_name}</span>
                                                {h.current_status && (
                                                    <span className={`text-xs font-medium ${statusStyle.text}`}>
                                                        {h.current_status}
                                                    </span>
                                                )}
                                            </div>
                                            {!readonly && (
                                                <div className="flex items-center gap-1">
                                                    <button onClick={() => openEditForm(h)} className="p-1 text-gray-400 hover:text-gray-600 transition">
                                                        <Pencil size={14} />
                                                    </button>
                                                    <button onClick={() => handleDelete(h.id)} className="p-1 text-gray-400 hover:text-red-500 transition">
                                                        <Trash2 size={14} />
                                                    </button>
                                                </div>
                                            )}
                                        </div>

                                        {/* Row 2: date + post-op */}
                                        <div className="flex items-center gap-3 mt-1 text-xs text-gray-500">
                                            {h.surgery_date && (
                                                <span>{new Date(h.surgery_date).toLocaleDateString("en-IN", { year: "numeric", month: "short", day: "numeric" })}</span>
                                            )}
                                            {h.months_post_op != null && (
                                                <span className="bg-gray-100 rounded-full px-2 py-0.5">{monthsToLabel(h.months_post_op)}</span>
                                            )}
                                            {h.surgery_type && (
                                                <span className="bg-blue-50 text-blue-600 rounded-full px-2 py-0.5">{h.surgery_type}</span>
                                            )}
                                        </div>

                                        {/* Row 3: notes */}
                                        {h.notes && (
                                            <div className="text-xs text-gray-500 italic mt-2">{h.notes}</div>
                                        )}
                                    </div>
                                </div>
                            );
                        })}
                    </div>
                </div>
            )}
        </div>
    );
}
