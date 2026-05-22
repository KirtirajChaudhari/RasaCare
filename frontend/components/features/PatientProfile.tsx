"use client";

import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import Link from "next/link";
import { ArrowLeft, Edit } from "lucide-react";
import { PrakritiQuestionnaire } from "@/components/PrakritiQuestionnaire";
import { QuestionnaireSelection } from "@/utils/doshaScoring";
import MedicalConditionsStep from "@/components/features/MedicalConditionsStep";

type PatientProfileView = "profile" | "prakriti";

const VIKRITI_OPTIONS = [
    { value: "",            label: "Not set" },
    { value: "Vata",        label: "Vata — dry, anxious, irregular" },
    { value: "Pitta",       label: "Pitta — inflamed, acidic, irritable" },
    { value: "Kapha",       label: "Kapha — congested, sluggish, heavy" },
    { value: "Vata-Pitta",  label: "Vata-Pitta — anxious + inflammatory" },
    { value: "Vata-Kapha",  label: "Vata-Kapha — irregular + congested" },
    { value: "Pitta-Kapha", label: "Pitta-Kapha — inflamed + congested" },
    { value: "Tridosha",    label: "Tridosha — all three imbalanced" },
    { value: "Sama",        label: "Sama — balanced (no override)" },
] as const;

function VIkritiDropdown({
    value,
    onChange,
    saving,
}: {
    value: string;
    onChange: (v: string) => void;
    saving: boolean;
}) {
    return (
        <div className="mt-3 rounded-lg border border-amber-200 bg-amber-50 p-3 space-y-1.5">
            <label className="block text-xs font-semibold text-amber-800 uppercase tracking-wide">
                Vikriti (Current Imbalance)
            </label>
            <select
                value={value}
                onChange={(e) => onChange(e.target.value)}
                disabled={saving}
                className="w-full border border-amber-200 rounded-lg px-3 py-2 text-sm text-gray-900 bg-white focus:outline-none focus:ring-2 focus:ring-amber-400 disabled:opacity-60"
            >
                {VIKRITI_OPTIONS.map((opt) => (
                    <option key={opt.value} value={opt.value}>{opt.label}</option>
                ))}
            </select>
            <p className="text-xs text-amber-700">
                Clinician-observed current dosha imbalance. Overrides Prakriti in diet generation when set.
            </p>
            {saving && <p className="text-xs text-amber-500">Saving…</p>}
        </div>
    );
}

export function PatientProfile({ id, view = "profile" }: { id: string; view?: PatientProfileView }) {
    const [patient, setPatient] = useState<any>(null);
    const [loading, setLoading] = useState(true);
    const [saving, setSaving] = useState(false);
    const [questionnaireLoading, setQuestionnaireLoading] = useState(true);
    const [predicting, setPredicting] = useState(false);
    const [prediction, setPrediction] = useState<any | null>(null);
    const [questions, setQuestions] = useState<Array<{ key: string; title: string; options: Array<{ value: number; label: string }> }>>([]);
    const [answers, setAnswers] = useState<Record<string, number>>({});
    const [selections, setSelections] = useState<QuestionnaireSelection[]>([]);
    const [scores, setScores] = useState({ Vata_score: 0, Pitta_score: 0, Kapha_score: 0 });
    const [vikriti, setVikriti] = useState("");
    const [savingVikriti, setSavingVikriti] = useState(false);
    const [showReassessment, setShowReassessment] = useState(false);
    const [activeConditions, setActiveConditions] = useState<string[]>([]);

    useEffect(() => {
        loadPatient();
    }, [id, view]);

    useEffect(() => {
        if (patient?.medical_conditions) {
            setActiveConditions(patient.medical_conditions);
        }
    }, [patient?.medical_conditions]);

    useEffect(() => {
        setVikriti(patient?.vikriti ?? "");
    }, [patient?.vikriti]);

    useEffect(() => {
        const shouldShowQuestionnaire = view === "prakriti" && (!patient?.prakriti || showReassessment);
        if (shouldShowQuestionnaire) {
            loadQuestionnaire();
        }
    }, [view, patient?.prakriti, showReassessment]);

    const loadPatient = async () => {
        try {
            setLoading(true);
            const data = await api.getPatient(id);
            setPatient(data);
        } catch (error) {
            console.error("Failed to load patient", error);
        } finally {
            setLoading(false);
        }
    };

    const loadQuestionnaire = async () => {
        setQuestionnaireLoading(true);
        try {
            const questionnaire = await api.getPrakritiQuestionnaire();
            setQuestions(questionnaire);
        } catch (error) {
            console.error("Failed to load questionnaire", error);
        } finally {
            setQuestionnaireLoading(false);
        }
    };

    const handlePredictPrakriti = async (payload: {
        answers: Record<string, number>;
        selections: QuestionnaireSelection[];
        scores: { Vata_score: number; Pitta_score: number; Kapha_score: number };
    }) => {
        setSelections(payload.selections);
        setScores(payload.scores);
        setPredicting(true);
        try {
            const result = await api.predictPrakritiQuestionnaire(payload.answers);
            setPrediction(result);
        } finally {
            setPredicting(false);
        }
    };

    const handleSaveClinicalProfile = async () => {
        if (!patient) return;
        setSaving(true);
        try {
            await api.updatePatient(patient.id, {
                prakriti: prediction?.predicted_prakriti || patient.prakriti,
            });
            await loadPatient();
        } finally {
            setSaving(false);
        }
    };

    const handleVikritiChange = async (value: string) => {
        setVikriti(value);
        setSavingVikriti(true);
        try {
            await api.patchPatient(patient.id, { vikriti: value || null });
            setPatient((prev: any) => ({ ...prev, vikriti: value || null }));
        } catch (error) {
            console.error("Failed to save vikriti", error);
        } finally {
            setSavingVikriti(false);
        }
    };

    if (loading) return <div>Loading...</div>;
    if (!patient) return <div>Patient not found</div>;

    return (
        <div className="space-y-6">
            <Link href="/doctor/dashboard" className="flex items-center text-gray-500 hover:text-green-600">
                <ArrowLeft size={20} className="mr-2" />
                Back to Patients
            </Link>

            <div className="flex justify-between items-start">
                <div>
                    <h1 className="text-3xl font-bold text-gray-900">{patient.name}</h1>
                    <p className="text-gray-500">
                        {patient.patient_code} • {patient.age} years • {patient.gender}
                    </p>
                </div>
                <div className="flex gap-2">
                    <Link
                        href={`/doctor/patient/${id}/diet/history`}
                        className="px-4 py-2 border border-gray-300 text-gray-700 rounded-lg hover:bg-gray-50 transition"
                    >
                        Diet History
                    </Link>
                    <Link
                        href={`/doctor/patient/${id}/diet/new`}
                        className="px-4 py-2 bg-green-600 text-white rounded-lg hover:bg-green-700 transition"
                    >
                        Create Diet Plan
                        {activeConditions.length > 0 && (
                            <span className="ml-2 inline-flex items-center justify-center w-5 h-5 rounded-full bg-white text-green-700 text-xs font-bold">
                                {activeConditions.length}
                            </span>
                        )}
                    </Link>
                </div>
            </div>

            <div className={`grid grid-cols-1 md:grid-cols-3 gap-6 ${view === "prakriti" ? "md:h-[calc(100vh-12rem)]" : ""}`}>
                <div className={`bg-white p-6 rounded-xl shadow-sm border border-gray-200 ${view === "prakriti" ? "md:col-span-1 md:sticky md:top-0 md:self-start" : "md:col-span-3"}`}>
                    <div className="flex justify-between items-center mb-4">
                        <h2 className="text-lg font-semibold text-gray-900">Clinical Profile</h2>
                        <button
                            onClick={() => alert("Edit profile feature coming soon!")}
                            className="text-green-600 hover:text-green-700"
                        >
                            <Edit size={16} />
                        </button>
                    </div>
                    <div className="space-y-4">
                        <div>
                            <label className="text-xs text-gray-500 uppercase font-semibold">Prakriti</label>
                            <div className="text-gray-900 font-medium">{patient.prakriti || "Not set"}</div>
                        </div>
                        <div>
                            <label className="text-xs text-gray-500 uppercase font-semibold">Vikriti</label>
                            <div className="text-gray-900 font-medium">{patient.vikriti || "Not set"}</div>
                        </div>
                        <div>
                            <label className="text-xs text-gray-500 uppercase font-semibold">Phone</label>
                            <div className="text-gray-900">{patient.phone}</div>
                        </div>
                        <div>
                            <label className="text-xs text-gray-500 uppercase font-semibold">Last Visit</label>
                            <div className="text-gray-900">{patient.last_visit ? new Date(patient.last_visit).toLocaleString() : "N/A"}</div>
                        </div>
                    </div>
                </div>

                {view === "prakriti" && (
                <div id="prakriti-assessment" className="bg-white p-6 rounded-xl shadow-sm border border-gray-200 md:col-span-2 md:h-full md:overflow-y-auto">
                    <h2 className="text-lg font-semibold text-gray-900 mb-4">Prakriti Assessment (20 MCQs)</h2>
                    {patient?.prakriti && !showReassessment ? (
                        <div className="space-y-4 rounded-lg border border-gray-200 bg-gray-50 p-4">
                            <div className="text-sm text-gray-700">
                                Prakriti is already assessed as <strong>{patient.prakriti}</strong>. Questionnaire is hidden for subsequent sessions.
                            </div>
                            <button
                                onClick={() => setShowReassessment(true)}
                                className="px-4 py-2 border border-gray-300 text-gray-700 rounded-lg hover:bg-gray-100"
                            >
                                Reassess Prakriti
                            </button>
                            <VIkritiDropdown value={vikriti} onChange={handleVikritiChange} saving={savingVikriti} />
                        </div>
                    ) : questionnaireLoading ? (
                        <div className="text-gray-600">Loading questionnaire...</div>
                    ) : (
                        <PrakritiQuestionnaire
                            questions={questions}
                            answers={answers}
                            onAnswerChange={(questionId, optionValue) => {
                                setAnswers((prev) => ({ ...prev, [questionId]: optionValue }));
                            }}
                            onSubmit={handlePredictPrakriti}
                            loading={predicting}
                        />
                    )}

                    {prediction && (
                        <div className="mt-4 space-y-2 rounded-lg bg-green-50 border border-green-200 px-4 py-3 text-sm text-green-900">
                            <div>
                                Predicted Prakriti: <strong>{prediction.predicted_prakriti}</strong> (confidence {Math.round(prediction.confidence_score * 100)}%)
                            </div>
                            {prediction.is_dual_constitution && prediction.combined_prakriti && (
                                <div className="rounded bg-indigo-50 border border-indigo-200 text-indigo-800 px-3 py-2">
                                    Dual Constitution: <strong>{prediction.combined_prakriti}</strong>
                                    {prediction.secondary_prakriti && (
                                        <span className="ml-1 text-xs opacity-75">(secondary: {prediction.secondary_prakriti})</span>
                                    )}
                                </div>
                            )}
                            <div>
                                Rule Score Profile: <strong>{prediction.score_profile}</strong> (Vata {scores.Vata_score}, Pitta {scores.Pitta_score}, Kapha {scores.Kapha_score})
                            </div>

                            {/* Source-aware decision banner */}
                            {prediction.decision_source === "rule_engine_dominant" && !prediction.ensemble_warning && (
                                <div className="rounded bg-green-100 border border-green-300 text-green-800 px-3 py-2">
                                    Rule engine indicates <strong>{prediction.predicted_prakriti}</strong> with strong dominance ({Math.round((prediction.rule_dominance ?? 0) * 100)}%). This is the clinical assessment.
                                </div>
                            )}
                            {prediction.decision_source === "rule_engine_dominant" && prediction.ensemble_warning && (
                                <div className="rounded bg-amber-100 border border-amber-300 text-amber-900 px-3 py-2">
                                    <span className="font-semibold">Clinical rules overrode ML.</span> {prediction.ensemble_warning}
                                </div>
                            )}
                            {prediction.decision_source === "ml_ambiguous_rules" && prediction.ensemble_warning && (
                                <div className="rounded bg-blue-50 border border-blue-200 text-blue-800 px-3 py-2">
                                    {prediction.ensemble_warning}
                                </div>
                            )}
                            {prediction.decision_source === "ml_only" && (
                                <div className="rounded bg-gray-100 border border-gray-200 text-gray-700 px-3 py-2">
                                    No rule scores available — ML prediction only.
                                </div>
                            )}
                            {/* Legacy fallback for responses without decision_source */}
                            {!prediction.decision_source && prediction.ensemble_warning && (
                                <div className="rounded bg-amber-100 border border-amber-200 text-amber-800 px-3 py-2">
                                    {prediction.ensemble_warning}
                                </div>
                            )}
                            <VIkritiDropdown value={vikriti} onChange={handleVikritiChange} saving={savingVikriti} />
                        </div>
                    )}

                    <div className="mt-4">
                        <button onClick={handleSaveClinicalProfile} disabled={saving} className="w-full px-4 py-2 bg-green-600 text-white rounded-lg hover:bg-green-700 disabled:opacity-60">
                            {saving ? "Saving..." : "Save Prakriti to Patient"}
                        </button>
                    </div>
                </div>
                )}
            </div>

            {/* Medical Conditions — shown on profile view only */}
            {view === "profile" && (
                <>
                    <div className="bg-white rounded-xl border border-gray-200 p-6">
                        <MedicalConditionsStep
                            patientId={patient.id}
                            currentConditions={patient.medical_conditions ?? []}
                            currentHba1c={patient.hba1c}
                            onSaved={(conditions) => setActiveConditions(conditions)}
                        />
                    </div>

                    {activeConditions.length > 0 && (
                        <div className="bg-amber-50 border border-amber-200 rounded-lg p-4">
                            <p className="text-xs font-semibold text-amber-700 uppercase tracking-wide mb-2">
                                Active Clinical Rules
                            </p>
                            <div className="flex flex-wrap gap-2">
                                {activeConditions.map((code) => (
                                    <span
                                        key={code}
                                        className="px-2 py-1 bg-amber-100 text-amber-800 rounded text-xs font-medium"
                                    >
                                        {code}
                                    </span>
                                ))}
                            </div>
                            <p className="text-xs text-amber-600 mt-2">
                                Diet plan will apply Joshi-protocol Pathya/Apathya rules for all active conditions.
                            </p>
                        </div>
                    )}
                </>
            )}
        </div>
    );
}
