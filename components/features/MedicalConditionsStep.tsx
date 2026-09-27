"use client";

import { useState, useEffect } from "react";
import { api, Condition } from "@/lib/api";
import { CheckCircle, FlaskConical, AlertCircle } from "lucide-react";

interface MedicalConditionsStepProps {
    patientId: string;
    currentConditions?: string[];
    currentHba1c?: number | null;
    onSaved: (conditions: string[], labValues: Record<string, number>) => void;
}

const CATEGORY_LABELS: Record<string, string> = {
    general:          "General",
    endocrine:        "Endocrine & Metabolic",
    joint:            "Joint & Musculoskeletal",
    reproductive:     "Women's Health",
    dermatology:      "Skin & Hair",
    gastrointestinal: "Gastrointestinal",
    respiratory:      "Respiratory",
    pediatric:        "Pediatric",
};

const CATEGORY_ORDER = [
    "endocrine",
    "joint",
    "reproductive",
    "dermatology",
    "gastrointestinal",
    "respiratory",
    "pediatric",
];

export default function MedicalConditionsStep({
    patientId,
    currentConditions = [],
    currentHba1c,
    onSaved,
}: MedicalConditionsStepProps) {
    const [conditions, setConditions] = useState<Condition[]>([]);
    const [selected, setSelected] = useState<Set<string>>(new Set(currentConditions));
    const [labValues, setLabValues] = useState<Record<string, string>>({
        hba1c: currentHba1c != null ? String(currentHba1c) : "",
    });
    const [saving, setSaving] = useState(false);
    const [error, setError] = useState<string | null>(null);
    const [saved, setSaved] = useState(false);

    useEffect(() => {
        api.getConditions().then((res) => {
            // Skip GENERAL — it is auto-applied by the backend for every patient
            const filtered = res.conditions
                .filter((c) => c.code !== "GENERAL")
                .sort((a, b) => a.display_order - b.display_order);
            setConditions(filtered);
        });
    }, []);

    // Reset "saved" badge if selection changes after a save
    const toggle = (code: string) => {
        setSelected((prev) => {
            const next = new Set(prev);
            if (next.has(code)) next.delete(code);
            else next.add(code);
            return next;
        });
        setSaved(false);
    };

    const handleSave = async () => {
        setSaving(true);
        setError(null);
        try {
            const payload: Record<string, unknown> = {
                medical_conditions: Array.from(selected),
            };
            if (labValues.hba1c !== "") {
                payload.hba1c = parseFloat(labValues.hba1c);
            }

            await api.patchPatient(patientId, payload);
            setSaved(true);

            const numericLabs: Record<string, number> = {};
            for (const [k, v] of Object.entries(labValues)) {
                if (v !== "") numericLabs[k] = parseFloat(v);
            }
            onSaved(Array.from(selected), numericLabs);
        } catch (err: unknown) {
            setError(err instanceof Error ? err.message : "Failed to save conditions");
        } finally {
            setSaving(false);
        }
    };

    // Group conditions by category
    const grouped = conditions.reduce<Record<string, Condition[]>>((acc, c) => {
        (acc[c.category] ??= []).push(c);
        return acc;
    }, {});

    return (
        <div className="space-y-6">
            <div>
                <h3 className="text-lg font-semibold text-gray-800">Pathya–Apathya protocols</h3>
                <p className="text-sm text-gray-500 mt-1">
                    Select the Joshi-protocol conditions that apply. The planner removes each protocol&apos;s
                    Apathya (unwholesome) foods and favours its Pathya foods.
                </p>
                <p className="text-xs text-gray-400 mt-1">
                    These are Pathya–Apathya protocol codes, not the 33 medical condition codes of the
                    clinical-constraint engine. Record medical and surgical history on the patient profile.
                </p>
            </div>

            {CATEGORY_ORDER.map((cat) => {
                const items = grouped[cat];
                if (!items?.length) return null;
                return (
                    <div key={cat}>
                        <h4 className="text-xs font-semibold uppercase tracking-wider text-gray-400 mb-2">
                            {CATEGORY_LABELS[cat] ?? cat}
                        </h4>
                        <div className="flex flex-wrap gap-2">
                            {items.map((cond) => {
                                const isSelected = selected.has(cond.code);
                                return (
                                    <div key={cond.code} className="flex flex-col gap-1">
                                        <button
                                            onClick={() => toggle(cond.code)}
                                            className={[
                                                "flex items-center gap-2 px-3 py-2 rounded-lg border text-sm font-medium",
                                                "transition-all duration-150 text-left",
                                                isSelected
                                                    ? "bg-green-50 border-green-500 text-green-800"
                                                    : "bg-white border-gray-200 text-gray-700 hover:border-green-300",
                                            ].join(" ")}
                                        >
                                            {isSelected && (
                                                <CheckCircle className="w-4 h-4 text-green-600 shrink-0" />
                                            )}
                                            <div>
                                                <div>{cond.name_en}</div>
                                                <div className="text-xs font-normal text-gray-500">
                                                    {cond.ayurvedic_name}
                                                </div>
                                            </div>
                                        </button>

                                        {isSelected && cond.requires_lab && (
                                            <div className="flex items-center gap-1 px-1">
                                                <FlaskConical className="w-3 h-3 text-amber-500" />
                                                <span className="text-xs text-gray-500 capitalize">
                                                    {cond.requires_lab}:
                                                </span>
                                                <input
                                                    type="number"
                                                    step="0.1"
                                                    placeholder="e.g. 7.2"
                                                    value={labValues[cond.requires_lab] ?? ""}
                                                    onChange={(e) =>
                                                        setLabValues((prev) => ({
                                                            ...prev,
                                                            [cond.requires_lab!]: e.target.value,
                                                        }))
                                                    }
                                                    className="w-20 text-xs border border-amber-300 rounded px-2 py-1"
                                                />
                                                {cond.requires_lab === "hba1c" && (
                                                    <span className="text-xs text-gray-400">%</span>
                                                )}
                                            </div>
                                        )}
                                    </div>
                                );
                            })}
                        </div>
                    </div>
                );
            })}

            {error && (
                <div className="flex items-center gap-2 text-red-600 text-sm bg-red-50 rounded-lg p-3">
                    <AlertCircle className="w-4 h-4 shrink-0" />
                    {error}
                </div>
            )}

            <div className="flex items-center gap-3 pt-2">
                <button
                    onClick={handleSave}
                    disabled={saving}
                    className="px-5 py-2 bg-green-600 hover:bg-green-700 text-white rounded-lg font-medium text-sm transition-colors disabled:opacity-50"
                >
                    {saving ? "Saving…" : "Save Conditions"}
                </button>
                {saved && (
                    <span className="flex items-center gap-1 text-green-600 text-sm">
                        <CheckCircle className="w-4 h-4" />
                        Saved — {selected.size} condition{selected.size !== 1 ? "s" : ""} active
                    </span>
                )}
                {selected.size === 0 && !saved && (
                    <span className="text-xs text-gray-400">
                        No conditions selected — GENERAL + Prakriti rules will still apply
                    </span>
                )}
            </div>
        </div>
    );
}
