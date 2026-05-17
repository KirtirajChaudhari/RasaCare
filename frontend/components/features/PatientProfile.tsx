"use client";

import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import Link from "next/link";
import { ArrowLeft, Edit } from "lucide-react";
import { PrakritiQuestionnaire } from "@/components/PrakritiQuestionnaire";
import { QuestionnaireSelection } from "@/utils/doshaScoring";

type PatientProfileView = "profile" | "prakriti";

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
    const [showReassessment, setShowReassessment] = useState(false);

    useEffect(() => {
        loadPatient();
    }, [id, view]);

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
                vikriti: vikriti || undefined,
            });
            await loadPatient();
        } finally {
            setSaving(false);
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
                            {prediction.ensemble_warning && (
                                <div className="rounded bg-amber-100 border border-amber-200 text-amber-800 px-3 py-2">
                                    {prediction.ensemble_warning}
                                </div>
                            )}
                        </div>
                    )}

                    <div className="mt-4 grid grid-cols-1 md:grid-cols-2 gap-3">
                        <input
                            className="border border-gray-300 rounded-lg px-3 py-2 text-gray-900"
                            placeholder="Current Vikriti (optional)"
                            value={vikriti}
                            onChange={(e) => setVikriti(e.target.value)}
                        />
                        <button onClick={handleSaveClinicalProfile} disabled={saving} className="px-4 py-2 bg-green-600 text-white rounded-lg hover:bg-green-700 disabled:opacity-60">
                            {saving ? "Saving..." : "Save to Patient"}
                        </button>
                    </div>
                </div>
                )}
            </div>
        </div>
    );
}
