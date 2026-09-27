"use client";

import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import { formatDate, formatDateTime } from "@/lib/formatDate";
import Link from "next/link";
import { ArrowLeft, Edit, Check } from "lucide-react";
import { PrakritiQuestionnaire } from "@/components/PrakritiQuestionnaire";
import { QuestionnaireSelection } from "@/utils/doshaScoring";
import MedicalConditionsStep from "@/components/features/MedicalConditionsStep";
import { MedicalHistoryPanel } from "@/components/features/MedicalHistoryPanel";
import { SurgicalHistoryPanel } from "@/components/features/SurgicalHistoryPanel";
import { TALLY_LABEL, decisionSourceText, headlineMeasure, modelProbabilities } from "@/lib/prakritiDisplay";

type PatientProfileView = "profile" | "prakriti";
type WizardStep = 1 | 2 | 3 | 4;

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

const WIZARD_STEPS: { id: WizardStep; label: string }[] = [
    { id: 1, label: "Assessment" },
    { id: 2, label: "Results" },
    { id: 3, label: "Protocols" },
    { id: 4, label: "Ready" },
];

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

function WizardStepper({ current }: { current: WizardStep }) {
    return (
        <div className="flex items-center justify-between gap-2 border-b border-gray-200 pb-4 mb-4">
            {WIZARD_STEPS.map((step, idx) => {
                const isCompleted = current > step.id;
                const isCurrent = current === step.id;
                return (
                    <div key={step.id} className="flex items-center flex-1">
                        <div className="flex items-center gap-2">
                            <div
                                className={`w-7 h-7 rounded-full flex items-center justify-center text-xs font-semibold ${
                                    isCompleted
                                        ? "bg-green-600 text-white"
                                        : isCurrent
                                        ? "bg-green-100 text-green-700 ring-2 ring-green-600"
                                        : "bg-gray-100 text-gray-400"
                                }`}
                            >
                                {isCompleted ? <Check size={14} /> : step.id}
                            </div>
                            <span
                                className={`text-xs font-medium hidden sm:inline ${
                                    isCompleted
                                        ? "text-green-700"
                                        : isCurrent
                                        ? "text-gray-900"
                                        : "text-gray-400"
                                }`}
                            >
                                {step.label}
                            </span>
                        </div>
                        {idx < WIZARD_STEPS.length - 1 && (
                            <div
                                className={`flex-1 h-px mx-2 ${
                                    isCompleted ? "bg-green-600" : "bg-gray-200"
                                }`}
                            />
                        )}
                    </div>
                );
            })}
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
    const [wizardStep, setWizardStep] = useState<WizardStep>(1);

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

    // Initialize wizard step based on prakriti presence
    useEffect(() => {
        if (view === "prakriti" && patient) {
            setWizardStep(patient.prakriti && !showReassessment ? 2 : 1);
        }
    }, [view, patient?.prakriti, showReassessment]);

    // Auto-advance to step 2 when prediction fires
    useEffect(() => {
        if (prediction && wizardStep === 1) {
            setWizardStep(2);
        }
    }, [prediction]);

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

    const renderWizardStep = () => {
        switch (wizardStep) {
            case 1:
                return (
                    <div>
                        <h2 className="text-lg font-semibold text-gray-900 mb-4">Prakriti Assessment (20 MCQs)</h2>
                        {patient?.prakriti && !showReassessment ? (
                            <div className="space-y-4 rounded-lg border border-gray-200 bg-gray-50 p-4">
                                <div className="text-sm text-gray-700">
                                    Prakriti is already assessed as <strong>{patient.prakriti}</strong>.
                                </div>
                                <button
                                    onClick={() => {
                                        setShowReassessment(true);
                                        setPrediction(null);
                                        setAnswers({});
                                    }}
                                    className="px-4 py-2 border border-gray-300 text-gray-700 rounded-lg hover:bg-gray-100"
                                >
                                    Reassess Prakriti
                                </button>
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
                    </div>
                );
            case 2:
                return (
                    <div>
                        <h2 className="text-lg font-semibold text-gray-900 mb-4">Prediction Results</h2>
                        {prediction ? (
                            <div className="space-y-2 rounded-lg bg-green-50 border border-green-200 px-4 py-3 text-sm text-green-900">
                                <div>
                                    Predicted Prakriti: <strong>{prediction.predicted_prakriti}</strong> ({Math.round(prediction.confidence_score * 100)}% {headlineMeasure(prediction)})
                                </div>
                                {decisionSourceText(prediction) && (
                                    <div className="text-xs text-green-800">{decisionSourceText(prediction)}</div>
                                )}
                                {modelProbabilities(prediction).length > 0 && (
                                    <div className="rounded bg-white border border-green-200 px-3 py-2 text-gray-800">
                                        <div className="text-xs font-semibold uppercase tracking-wide text-gray-500">
                                            {prediction.inference_mode === "heuristic" ? "Heuristic fallback (model not loaded)" : "XGBoost model — calibrated probabilities"}
                                        </div>
                                        <div className="mt-1">
                                            {modelProbabilities(prediction).map(({ label, pct }) => `${label} ${pct}%`).join(" · ")}
                                        </div>
                                        {prediction.ml_raw_prediction && (
                                            <div className="text-xs text-gray-500 mt-1">Model&apos;s top class: {prediction.ml_raw_prediction}</div>
                                        )}
                                    </div>
                                )}
                                {prediction.is_dual_constitution && prediction.combined_prakriti && (
                                    <div className="rounded bg-indigo-50 border border-indigo-200 text-indigo-800 px-3 py-2">
                                        Dual (Dvandvaja) constitution from the model: <strong>{prediction.combined_prakriti}</strong>
                                        {prediction.secondary_prakriti && (
                                            <span className="ml-1 text-xs opacity-75">(secondary: {prediction.secondary_prakriti})</span>
                                        )}
                                    </div>
                                )}
                                <div>
                                    {TALLY_LABEL}: <strong>{prediction.score_profile}</strong> (Vata {scores.Vata_score}, Pitta {scores.Pitta_score}, Kapha {scores.Kapha_score})
                                </div>

                                {prediction.decision_source === "rule_engine_dominant" && prediction.ensemble_warning && (
                                    <div className="rounded bg-amber-100 border border-amber-300 text-amber-900 px-3 py-2">
                                        <span className="font-semibold">Questionnaire tally overrode the model.</span> {prediction.ensemble_warning}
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
                                {!prediction.decision_source && prediction.ensemble_warning && (
                                    <div className="rounded bg-amber-100 border border-amber-200 text-amber-800 px-3 py-2">
                                        {prediction.ensemble_warning}
                                    </div>
                                )}
                            </div>
                        ) : (
                            <div className="rounded-lg border border-gray-200 bg-gray-50 p-4 text-sm text-gray-700">
                                Current Prakriti on record: <strong>{patient.prakriti || "Not set"}</strong>.
                                {!patient.prakriti && " Go back to Step 1 to run the assessment."}
                            </div>
                        )}
                        <VIkritiDropdown value={vikriti} onChange={handleVikritiChange} saving={savingVikriti} />
                    </div>
                );
            case 3:
                return (
                    <div>
                        <h2 className="text-lg font-semibold text-gray-900 mb-4">Pathya–Apathya protocols</h2>
                        <MedicalConditionsStep
                            patientId={patient.id}
                            currentConditions={patient.medical_conditions ?? []}
                            currentHba1c={patient.hba1c}
                            onSaved={(conditions) => {
                                setActiveConditions(conditions);
                                setPatient((prev: any) => ({ ...prev, medical_conditions: conditions }));
                            }}
                        />
                    </div>
                );
            case 4:
                return (
                    <div>
                        <h2 className="text-lg font-semibold text-gray-900 mb-4">Ready to Generate Diet Plan</h2>
                        <div className="rounded-lg border border-green-200 bg-green-50 p-5 space-y-4">
                            <div>
                                <p className="text-xs font-semibold text-gray-600 uppercase tracking-wide mb-1">Prakriti</p>
                                <span className="inline-block px-3 py-1 rounded-full bg-green-100 text-green-800 text-sm font-medium">
                                    {patient.prakriti || "Not set"}
                                </span>
                            </div>
                            {patient.vikriti && (
                                <div>
                                    <p className="text-xs font-semibold text-gray-600 uppercase tracking-wide mb-1">Vikriti</p>
                                    <span className="inline-block px-3 py-1 rounded-full bg-amber-100 text-amber-800 text-sm font-medium">
                                        {patient.vikriti}
                                    </span>
                                </div>
                            )}
                            <div>
                                <p className="text-xs font-semibold text-gray-600 uppercase tracking-wide mb-2">Pathya–Apathya protocols</p>
                                {activeConditions.length > 0 ? (
                                    <div className="flex flex-wrap gap-2">
                                        {activeConditions.map((code) => (
                                            <span key={code} className="px-2 py-1 bg-white border border-amber-200 text-amber-800 rounded text-xs font-medium">
                                                {code}
                                            </span>
                                        ))}
                                    </div>
                                ) : (
                                    <span className="text-sm text-gray-500">None</span>
                                )}
                            </div>
                        </div>
                        <Link
                            href={`/doctor/patient/${id}/diet/new`}
                            className="mt-4 block w-full text-center px-4 py-3 bg-green-600 text-white rounded-lg hover:bg-green-700 font-semibold transition"
                        >
                            Create Diet Plan →
                        </Link>
                        <Link
                            href={`/doctor/patient/${id}`}
                            className="mt-2 block w-full text-center px-4 py-2 text-sm text-gray-600 hover:text-gray-900"
                        >
                            Back to Patient Profile
                        </Link>
                    </div>
                );
        }
    };

    const renderWizardNav = () => {
        switch (wizardStep) {
            case 1:
                return (
                    <div className="flex justify-end">
                        <button
                            onClick={() => setWizardStep(2)}
                            disabled={!patient.prakriti && !prediction}
                            className="px-4 py-2 bg-green-600 text-white rounded-lg hover:bg-green-700 disabled:opacity-50 disabled:cursor-not-allowed"
                        >
                            Continue →
                        </button>
                    </div>
                );
            case 2:
                return (
                    <div className="flex justify-between">
                        <button
                            onClick={() => setWizardStep(1)}
                            className="px-4 py-2 border border-gray-300 text-gray-700 rounded-lg hover:bg-gray-50"
                        >
                            ← Back
                        </button>
                        <button
                            onClick={async () => {
                                await handleSaveClinicalProfile();
                                setWizardStep(3);
                            }}
                            disabled={saving}
                            className="px-4 py-2 bg-green-600 text-white rounded-lg hover:bg-green-700 disabled:opacity-60"
                        >
                            {saving ? "Saving..." : "Save Prakriti & Continue →"}
                        </button>
                    </div>
                );
            case 3:
                return (
                    <div className="flex justify-between">
                        <button
                            onClick={() => setWizardStep(2)}
                            className="px-4 py-2 border border-gray-300 text-gray-700 rounded-lg hover:bg-gray-50"
                        >
                            ← Back
                        </button>
                        <button
                            onClick={() => setWizardStep(4)}
                            className="px-4 py-2 bg-green-600 text-white rounded-lg hover:bg-green-700"
                        >
                            Save & Finish →
                        </button>
                    </div>
                );
            case 4:
                return (
                    <div className="flex justify-start">
                        <button
                            onClick={() => setWizardStep(3)}
                            className="px-4 py-2 border border-gray-300 text-gray-700 rounded-lg hover:bg-gray-50"
                        >
                            ← Back
                        </button>
                    </div>
                );
        }
    };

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
                        {patient.patient_code} • {(() => {
                            if (patient.age != null) return `${patient.age} years`;
                            if (!patient.dob) return "—";
                            const b = new Date(patient.dob);
                            const t = new Date();
                            let a = t.getFullYear() - b.getFullYear();
                            if (t.getMonth() < b.getMonth() || (t.getMonth() === b.getMonth() && t.getDate() < b.getDate())) a--;
                            return a > 0 ? `${a} years` : "—";
                        })()} • {patient.gender}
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
                            <label className="text-xs text-gray-500 uppercase font-semibold" title="Last profile edit or plan generation">Last updated</label>
                            <div className="text-gray-900">{formatDateTime(patient.last_visit, "N/A")}</div>
                        </div>
                    </div>
                </div>

                {view === "prakriti" && (
                    <div className="md:col-span-2 md:h-full bg-white rounded-xl shadow-sm border border-gray-200 flex flex-col">
                        <div className="p-6 pb-0">
                            <WizardStepper current={wizardStep} />
                        </div>
                        <div className="flex-1 overflow-y-auto px-6 pb-4">
                            {renderWizardStep()}
                        </div>
                        <div className="border-t border-gray-200 bg-gray-50 px-6 py-3 rounded-b-xl">
                            {renderWizardNav()}
                        </div>
                    </div>
                )}
            </div>

            {/* Pathya–Apathya protocols — shown on profile view only */}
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
                                Active Pathya–Apathya protocols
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

                    {/* Structured medical and surgical history (AUDIT.md E2) */}
                    <div className="bg-white rounded-xl border border-gray-200 p-6 space-y-2">
                        <h2 className="text-lg font-semibold text-gray-900">Medical history</h2>
                        <p className="text-xs text-gray-500">
                            Medical codes that map to a Pathya–Apathya protocol are applied by the planner. The
                            clinical-constraint engine (protein, carbohydrate and fat caps) is not yet part of plan
                            generation, so these records do not set nutrient caps.
                        </p>
                        <MedicalHistoryPanel patientId={patient.id} />
                    </div>
                    <div className="bg-white rounded-xl border border-gray-200 p-6 space-y-2">
                        <h2 className="text-lg font-semibold text-gray-900">Surgical history</h2>
                        <SurgicalHistoryPanel patientId={patient.id} />
                    </div>
                </>
            )}
        </div>
    );
}
