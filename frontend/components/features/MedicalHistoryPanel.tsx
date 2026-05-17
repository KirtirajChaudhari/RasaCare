"use client";

import { useEffect, useState } from "react";
import { api, MedicalHistory } from "@/lib/api";
import { Plus, Pencil, Trash2, ChevronDown, ChevronUp, X, Loader2 } from "lucide-react";

/* ── Lab field display metadata ──────────────────────────────────────── */

const LAB_FIELD_META: Record<string, { label: string; unit: string }> = {
    hba1c: { label: "HbA1c", unit: "%" },
    egfr: { label: "eGFR", unit: "mL/min" },
    bmi: { label: "BMI", unit: "kg/m²" },
    bp_systolic: { label: "Systolic BP", unit: "mmHg" },
    bp_diastolic: { label: "Diastolic BP", unit: "mmHg" },
    cholesterol_total: { label: "Total Chol.", unit: "mg/dL" },
    cholesterol_ldl: { label: "LDL", unit: "mg/dL" },
    cholesterol_hdl: { label: "HDL", unit: "mg/dL" },
    triglycerides: { label: "Triglycerides", unit: "mg/dL" },
    uric_acid: { label: "Uric Acid", unit: "mg/dL" },
    creatinine: { label: "Creatinine", unit: "mg/dL" },
    tsh: { label: "TSH", unit: "mIU/L" },
};

const ALL_LAB_KEYS = Object.keys(LAB_FIELD_META);

const SEVERITY_STYLES: Record<string, string> = {
    mild: "bg-green-100 text-green-700",
    moderate: "bg-yellow-100 text-yellow-700",
    severe: "bg-red-100 text-red-700",
    controlled: "bg-blue-100 text-blue-700",
    remission: "bg-purple-100 text-purple-700",
};

const SEVERITY_OPTIONS = ["mild", "moderate", "severe", "controlled", "remission"];

/* ── Condition codes (static fallback — no /constants endpoint yet) ─── */

const CONDITION_GROUPS: Record<string, { code: string; name: string }[]> = {
    "Metabolic / Endocrine": [
        { code: "T2DM", name: "Type 2 Diabetes Mellitus" },
        { code: "T1DM", name: "Type 1 Diabetes Mellitus" },
        { code: "PRE_DM", name: "Pre-Diabetes" },
        { code: "HYPOTHYROID", name: "Hypothyroidism" },
        { code: "HYPERTHYROID", name: "Hyperthyroidism" },
        { code: "OBESITY", name: "Obesity" },
        { code: "METABOLIC_SYNDROME", name: "Metabolic Syndrome" },
        { code: "PCOD", name: "PCOD / PCOS" },
    ],
    "Renal": [
        { code: "CKD_3", name: "CKD Stage 3" },
        { code: "CKD_4", name: "CKD Stage 4" },
        { code: "CKD_5", name: "CKD Stage 5 (Dialysis)" },
        { code: "KIDNEY_STONES_CALCIUM", name: "Kidney Stones (Calcium)" },
        { code: "KIDNEY_STONES_URATE", name: "Kidney Stones (Urate)" },
    ],
    "Cardiovascular": [
        { code: "HTN", name: "Hypertension" },
        { code: "CHF", name: "Congestive Heart Failure" },
        { code: "CAD", name: "Coronary Artery Disease" },
        { code: "DYSLIPIDEMIA", name: "Dyslipidemia" },
    ],
    "Gastrointestinal": [
        { code: "GERD", name: "GERD / Acid Reflux" },
        { code: "IBS", name: "Irritable Bowel Syndrome" },
        { code: "IBD_CROHN", name: "Crohn's Disease" },
        { code: "IBD_UC", name: "Ulcerative Colitis" },
        { code: "CELIAC", name: "Celiac Disease" },
        { code: "FATTY_LIVER", name: "Fatty Liver (NAFLD)" },
        { code: "CIRRHOSIS", name: "Liver Cirrhosis" },
        { code: "PANCREATITIS", name: "Pancreatitis" },
    ],
    "Musculoskeletal / Rheumatic": [
        { code: "GOUT", name: "Gout" },
        { code: "RA", name: "Rheumatoid Arthritis" },
        { code: "OSTEOPOROSIS", name: "Osteoporosis" },
    ],
    "Other": [
        { code: "ANEMIA_IRON", name: "Iron-Deficiency Anemia" },
        { code: "ANEMIA_B12", name: "B12 / Folate Deficiency Anemia" },
    ],
};

const CODE_TO_NAME: Record<string, string> = {};
Object.values(CONDITION_GROUPS).flat().forEach((c) => { CODE_TO_NAME[c.code] = c.name; });

/* Relevant lab fields per condition */
const LAB_FIELDS_BY_CONDITION: Record<string, string[]> = {
    T2DM: ["hba1c", "bmi", "cholesterol_total", "triglycerides"],
    T1DM: ["hba1c", "bmi"],
    PRE_DM: ["hba1c", "bmi"],
    CKD_3: ["egfr", "creatinine", "bp_systolic", "bp_diastolic"],
    CKD_4: ["egfr", "creatinine", "bp_systolic", "bp_diastolic"],
    CKD_5: ["egfr", "creatinine", "bp_systolic", "bp_diastolic"],
    HTN: ["bp_systolic", "bp_diastolic"],
    GOUT: ["uric_acid", "creatinine"],
    HYPOTHYROID: ["tsh", "cholesterol_total"],
    HYPERTHYROID: ["tsh"],
    DYSLIPIDEMIA: ["cholesterol_total", "cholesterol_ldl", "cholesterol_hdl", "triglycerides"],
    CAD: ["cholesterol_total", "cholesterol_ldl", "cholesterol_hdl", "triglycerides", "bp_systolic", "bp_diastolic"],
    CHF: ["bp_systolic", "bp_diastolic", "egfr", "creatinine"],
    OBESITY: ["bmi", "cholesterol_total", "triglycerides", "hba1c"],
    METABOLIC_SYNDROME: ["bmi", "hba1c", "bp_systolic", "bp_diastolic", "triglycerides", "cholesterol_hdl"],
    FATTY_LIVER: ["bmi", "cholesterol_total", "triglycerides"],
    KIDNEY_STONES_CALCIUM: ["creatinine", "uric_acid"],
    KIDNEY_STONES_URATE: ["uric_acid", "creatinine"],
    ANEMIA_IRON: [],
    ANEMIA_B12: [],
    OSTEOPOROSIS: [],
};

const emptyForm = (): Partial<MedicalHistory> & { condition_code: string; current_medications: string[] } => ({
    condition_code: "",
    condition_name: "",
    severity: null,
    diagnosed_on: null,
    hba1c: null, egfr: null, bmi: null, bp_systolic: null, bp_diastolic: null,
    cholesterol_total: null, cholesterol_ldl: null, cholesterol_hdl: null,
    triglycerides: null, uric_acid: null, creatinine: null, tsh: null,
    notes: null,
    is_active: true,
    current_medications: [],
});

export function MedicalHistoryPanel({ patientId, readonly = false }: {
    patientId: string;
    readonly?: boolean;
}) {
    const [histories, setHistories] = useState<MedicalHistory[]>([]);
    const [loading, setLoading] = useState(true);
    const [showAddForm, setShowAddForm] = useState(false);
    const [editingId, setEditingId] = useState<string | null>(null);
    const [formData, setFormData] = useState(emptyForm());
    const [saving, setSaving] = useState(false);
    const [feedback, setFeedback] = useState<{ type: "success" | "error"; message: string } | null>(null);
    const [expandedCards, setExpandedCards] = useState<Record<string, boolean>>({});
    const [medInput, setMedInput] = useState("");

    useEffect(() => {
        loadHistories();
    }, [patientId]);

    useEffect(() => {
        if (feedback) {
            const t = setTimeout(() => setFeedback(null), 3000);
            return () => clearTimeout(t);
        }
    }, [feedback]);

    const loadHistories = async () => {
        try {
            setLoading(true);
            const data = await api.getMedicalHistories(patientId);
            setHistories(data);
        } catch (err) {
            console.error("Failed to load medical histories", err);
        } finally {
            setLoading(false);
        }
    };

    const openAddForm = () => {
        setFormData(emptyForm());
        setEditingId(null);
        setShowAddForm(true);
        setMedInput("");
    };

    const openEditForm = (h: MedicalHistory) => {
        setFormData({
            ...h,
            current_medications: (h as any).current_medications || [],
        });
        setEditingId(h.id);
        setShowAddForm(true);
        setMedInput("");
    };

    const closeForm = () => {
        setShowAddForm(false);
        setEditingId(null);
        setFormData(emptyForm());
    };

    const handleConditionChange = (code: string) => {
        setFormData((prev) => ({
            ...prev,
            condition_code: code,
            condition_name: CODE_TO_NAME[code] || code,
        }));
    };

    const handleLabChange = (field: string, value: string) => {
        setFormData((prev) => ({
            ...prev,
            [field]: value === "" ? null : parseFloat(value),
        }));
    };

    const addMedication = () => {
        const med = medInput.trim();
        if (!med) return;
        setFormData((prev) => ({
            ...prev,
            current_medications: [...(prev.current_medications || []), med],
        }));
        setMedInput("");
    };

    const removeMedication = (idx: number) => {
        setFormData((prev) => ({
            ...prev,
            current_medications: (prev.current_medications || []).filter((_, i) => i !== idx),
        }));
    };

    const handleSave = async () => {
        if (!formData.condition_code) {
            setFeedback({ type: "error", message: "Please select a condition." });
            return;
        }
        setSaving(true);
        try {
            const payload: Record<string, unknown> = { ...formData };
            // Clean up any frontend-only fields
            delete payload.current_medications;
            delete payload.id;
            delete payload.patient_id;
            delete payload.created_at;
            delete payload.updated_at;

            if (editingId) {
                await api.updateMedicalHistory(patientId, editingId, payload as Partial<MedicalHistory>);
                setFeedback({ type: "success", message: "Condition updated successfully." });
            } else {
                await api.addMedicalHistory(patientId, payload as Partial<MedicalHistory>);
                setFeedback({ type: "success", message: "Condition added successfully." });
            }
            await loadHistories();
            closeForm();
        } catch (err: any) {
            setFeedback({ type: "error", message: err?.message || "Failed to save condition." });
        } finally {
            setSaving(false);
        }
    };

    const handleDelete = async (historyId: string) => {
        if (!confirm("Remove this condition record?")) return;
        try {
            await api.deleteMedicalHistory(patientId, historyId);
            setFeedback({ type: "success", message: "Condition removed." });
            await loadHistories();
        } catch (err: any) {
            setFeedback({ type: "error", message: err?.message || "Failed to delete." });
        }
    };

    const toggleExpand = (id: string) =>
        setExpandedCards((prev) => ({ ...prev, [id]: !prev[id] }));

    const relevantLabs = LAB_FIELDS_BY_CONDITION[formData.condition_code] || ALL_LAB_KEYS;
    const hasLabs = (h: MedicalHistory) =>
        ALL_LAB_KEYS.some((k) => (h as any)[k] != null);

    return (
        <div className="bg-white p-6 rounded-xl shadow-sm border border-gray-200">
            {/* Header */}
            <div className="flex items-center justify-between mb-4">
                <div className="flex items-center gap-2">
                    <h2 className="text-lg font-semibold text-gray-800">Medical History</h2>
                    {histories.length > 0 && (
                        <span className="bg-green-100 text-green-800 text-xs rounded-full px-2 py-0.5 font-medium">
                            {histories.length}
                        </span>
                    )}
                </div>
                {!readonly && (
                    <button
                        onClick={openAddForm}
                        className="flex items-center gap-1 px-3 py-1.5 bg-green-600 text-white text-sm rounded-lg hover:bg-green-700 transition"
                    >
                        <Plus size={16} /> Add Condition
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
                            {editingId ? "Edit Condition" : "Add New Condition"}
                        </h3>
                        <button onClick={closeForm} className="text-gray-400 hover:text-gray-600">
                            <X size={18} />
                        </button>
                    </div>

                    {/* Condition select */}
                    <div>
                        <label className="text-xs text-gray-500 uppercase font-semibold block mb-1">Condition</label>
                        <select
                            value={formData.condition_code}
                            onChange={(e) => handleConditionChange(e.target.value)}
                            className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-green-500"
                        >
                            <option value="">Select a condition...</option>
                            {Object.entries(CONDITION_GROUPS).map(([group, conditions]) => (
                                <optgroup key={group} label={group}>
                                    {conditions.map((c) => (
                                        <option key={c.code} value={c.code}>{c.name}</option>
                                    ))}
                                </optgroup>
                            ))}
                        </select>
                    </div>

                    {/* Severity */}
                    <div>
                        <label className="text-xs text-gray-500 uppercase font-semibold block mb-1">Severity</label>
                        <div className="flex flex-wrap gap-2">
                            {SEVERITY_OPTIONS.map((s) => (
                                <button
                                    key={s}
                                    type="button"
                                    onClick={() => setFormData((prev) => ({ ...prev, severity: s }))}
                                    className={`rounded-full border px-3 py-1 text-xs font-medium transition ${
                                        formData.severity === s
                                            ? "bg-green-600 text-white border-green-600"
                                            : "bg-white text-gray-700 border-gray-300 hover:border-green-400"
                                    }`}
                                >
                                    {s}
                                </button>
                            ))}
                        </div>
                    </div>

                    {/* Diagnosed Date */}
                    <div>
                        <label className="text-xs text-gray-500 uppercase font-semibold block mb-1">Diagnosed Date</label>
                        <input
                            type="date"
                            value={formData.diagnosed_on || ""}
                            onChange={(e) => setFormData((prev) => ({ ...prev, diagnosed_on: e.target.value || null }))}
                            className="border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-green-500"
                        />
                    </div>

                    {/* Dynamic Lab Fields */}
                    {formData.condition_code && relevantLabs.length > 0 && (
                        <div>
                            <label className="text-xs text-gray-500 uppercase font-semibold block mb-2">Lab Values</label>
                            <div className="grid grid-cols-2 gap-3">
                                {relevantLabs.map((key) => {
                                    const meta = LAB_FIELD_META[key];
                                    if (!meta) return null;
                                    return (
                                        <div key={key}>
                                            <label className="text-xs text-gray-500 block mb-0.5">
                                                {meta.label} ({meta.unit})
                                            </label>
                                            <input
                                                type="number"
                                                step="any"
                                                value={(formData as any)[key] ?? ""}
                                                onChange={(e) => handleLabChange(key, e.target.value)}
                                                className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-green-500"
                                                placeholder={meta.unit}
                                            />
                                        </div>
                                    );
                                })}
                            </div>
                        </div>
                    )}

                    {/* No specific labs — show free text */}
                    {formData.condition_code && relevantLabs.length === 0 && (
                        <div>
                            <label className="text-xs text-gray-500 uppercase font-semibold block mb-1">Lab Notes</label>
                            <textarea
                                rows={2}
                                value={formData.notes || ""}
                                onChange={(e) => setFormData((prev) => ({ ...prev, notes: e.target.value || null }))}
                                className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-green-500"
                                placeholder="Any relevant lab observations..."
                            />
                        </div>
                    )}

                    {/* Medications */}
                    <div>
                        <label className="text-xs text-gray-500 uppercase font-semibold block mb-1">Current Medications</label>
                        <div className="flex gap-2 mb-2">
                            <input
                                type="text"
                                value={medInput}
                                onChange={(e) => setMedInput(e.target.value)}
                                onKeyDown={(e) => { if (e.key === "Enter") { e.preventDefault(); addMedication(); } }}
                                className="flex-1 border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-green-500"
                                placeholder="e.g. Metformin 500mg"
                            />
                            <button
                                type="button"
                                onClick={addMedication}
                                className="px-3 py-2 bg-gray-200 text-gray-700 text-sm rounded-lg hover:bg-gray-300 transition"
                            >
                                Add
                            </button>
                        </div>
                        {(formData.current_medications || []).length > 0 && (
                            <div className="flex flex-wrap gap-1">
                                {formData.current_medications!.map((med, i) => (
                                    <span key={i} className="inline-flex items-center gap-1 bg-gray-100 rounded-full px-2 py-1 text-xs text-gray-700">
                                        {med}
                                        <button onClick={() => removeMedication(i)} className="text-gray-400 hover:text-gray-600">
                                            <X size={12} />
                                        </button>
                                    </span>
                                ))}
                            </div>
                        )}
                    </div>

                    {/* Notes */}
                    {relevantLabs.length > 0 && (
                        <div>
                            <label className="text-xs text-gray-500 uppercase font-semibold block mb-1">Notes</label>
                            <textarea
                                rows={2}
                                value={formData.notes || ""}
                                onChange={(e) => setFormData((prev) => ({ ...prev, notes: e.target.value || null }))}
                                className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-green-500"
                                placeholder="Additional notes..."
                            />
                        </div>
                    )}

                    {/* Form actions */}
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
            {loading && <p className="text-sm text-gray-500">Loading medical history...</p>}

            {/* Empty state */}
            {!loading && histories.length === 0 && !showAddForm && (
                <div className="border border-dashed border-gray-300 rounded-xl p-6 text-center text-gray-500 text-sm">
                    No conditions recorded.
                </div>
            )}

            {/* Conditions list */}
            <div className="space-y-3">
                {histories.map((h) => (
                    <div key={h.id} className="bg-gray-50 rounded-xl p-4 border border-gray-200">
                        {/* Row 1: name + severity + actions */}
                        <div className="flex items-center justify-between">
                            <div className="flex items-center gap-2 flex-wrap">
                                <span className="font-semibold text-gray-800">{h.condition_name}</span>
                                {h.severity && (
                                    <span className={`text-xs rounded-full px-2 py-0.5 font-medium ${SEVERITY_STYLES[h.severity] || "bg-gray-100 text-gray-600"}`}>
                                        {h.severity}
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

                        {/* Row 2: diagnosed date */}
                        {h.diagnosed_on && (
                            <div className="text-xs text-gray-500 mt-1">
                                Diagnosed: {new Date(h.diagnosed_on).toLocaleDateString("en-IN", { year: "numeric", month: "short" })}
                            </div>
                        )}

                        {/* Row 3: expandable labs */}
                        {hasLabs(h) && (
                            <div className="mt-2">
                                <button
                                    onClick={() => toggleExpand(h.id)}
                                    className="flex items-center gap-1 text-xs text-gray-500 hover:text-gray-700 transition"
                                >
                                    {expandedCards[h.id] ? <ChevronUp size={14} /> : <ChevronDown size={14} />}
                                    Lab Values
                                </button>
                                {expandedCards[h.id] && (
                                    <div className="grid grid-cols-2 sm:grid-cols-3 gap-x-4 gap-y-1 mt-2">
                                        {ALL_LAB_KEYS.map((key) => {
                                            const val = (h as any)[key];
                                            if (val == null) return null;
                                            const meta = LAB_FIELD_META[key];
                                            return (
                                                <div key={key} className="text-xs text-gray-600">
                                                    <span className="text-gray-400">{meta.label}:</span>{" "}
                                                    <span className="font-medium">{val} {meta.unit}</span>
                                                </div>
                                            );
                                        })}
                                    </div>
                                )}
                            </div>
                        )}

                        {/* Row 4: notes */}
                        {h.notes && (
                            <div className="text-xs text-gray-500 italic mt-1">{h.notes}</div>
                        )}
                    </div>
                ))}
            </div>
        </div>
    );
}
