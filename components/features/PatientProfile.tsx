"use client";

import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import Link from "next/link";
import { ArrowLeft, Edit, FileText } from "lucide-react";

export function PatientProfile({ id }: { id: string }) {
    const [patient, setPatient] = useState<any>(null);
    const [loading, setLoading] = useState(true);
    const [saving, setSaving] = useState(false);
    const [prediction, setPrediction] = useState<{ predicted_prakriti: string; confidence_score: number } | null>(null);
    const [assessment, setAssessment] = useState({
        age: "",
        gender: "",
        digestion: "",
        sleep_pattern: "",
        appetite: "",
        body_frame: "",
        energy_level: "",
        skin_type: "",
        temperature_preference: "",
        bowel_pattern: "",
        vikriti: "",
    });

    useEffect(() => {
        loadPatient();
    }, [id]);

    const loadPatient = async () => {
        try {
            setLoading(true);
            const data = await api.getPatient(id);
            setPatient(data);
            setAssessment((prev) => ({
                ...prev,
                age: data.age ? String(data.age) : "",
                gender: data.gender || "",
            }));
        } catch (error) {
            console.error("Failed to load patient", error);
        } finally {
            setLoading(false);
        }
    };

    const handlePredictPrakriti = async () => {
        const payload = {
            age: Number(assessment.age || 0),
            gender: assessment.gender || "unknown",
            digestion: assessment.digestion,
            sleep_pattern: assessment.sleep_pattern,
            appetite: assessment.appetite,
            body_frame: assessment.body_frame,
            energy_level: assessment.energy_level,
            skin_type: assessment.skin_type,
            temperature_preference: assessment.temperature_preference,
            bowel_pattern: assessment.bowel_pattern,
        };

        const result = await api.predictPrakriti(payload);
        setPrediction(result);
    };

    const handleSaveClinicalProfile = async () => {
        if (!patient) return;

        setSaving(true);
        try {
            await api.updatePatient(patient.id, {
                age: assessment.age ? Number(assessment.age) : undefined,
                gender: assessment.gender || undefined,
                prakriti: prediction?.predicted_prakriti || patient.prakriti,
                vikriti: assessment.vikriti || undefined,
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
                <Link
                    href={`/doctor/patient/${id}/diet/new`}
                    className="px-4 py-2 bg-green-600 text-white rounded-lg hover:bg-green-700 transition"
                >
                    Create Diet Plan
                </Link>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
                <div className="bg-white p-6 rounded-xl shadow-sm border border-gray-200 md:col-span-1">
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

                <div className="bg-white p-6 rounded-xl shadow-sm border border-gray-200 md:col-span-2">
                    <h2 className="text-lg font-semibold text-gray-900 mb-4">ML Prakriti Assessment</h2>
                    <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                        <input className="border border-gray-300 rounded-lg px-3 py-2" placeholder="Age" type="number" value={assessment.age} onChange={(e) => setAssessment({ ...assessment, age: e.target.value })} />
                        <select className="border border-gray-300 rounded-lg px-3 py-2" value={assessment.gender} onChange={(e) => setAssessment({ ...assessment, gender: e.target.value })}>
                            <option value="">Gender</option>
                            <option value="Male">Male</option>
                            <option value="Female">Female</option>
                            <option value="Other">Other</option>
                        </select>
                        <input className="border border-gray-300 rounded-lg px-3 py-2" placeholder="Digestion" value={assessment.digestion} onChange={(e) => setAssessment({ ...assessment, digestion: e.target.value })} />
                        <input className="border border-gray-300 rounded-lg px-3 py-2" placeholder="Sleep Pattern" value={assessment.sleep_pattern} onChange={(e) => setAssessment({ ...assessment, sleep_pattern: e.target.value })} />
                        <input className="border border-gray-300 rounded-lg px-3 py-2" placeholder="Appetite" value={assessment.appetite} onChange={(e) => setAssessment({ ...assessment, appetite: e.target.value })} />
                        <input className="border border-gray-300 rounded-lg px-3 py-2" placeholder="Body Frame" value={assessment.body_frame} onChange={(e) => setAssessment({ ...assessment, body_frame: e.target.value })} />
                        <input className="border border-gray-300 rounded-lg px-3 py-2" placeholder="Energy Level" value={assessment.energy_level} onChange={(e) => setAssessment({ ...assessment, energy_level: e.target.value })} />
                        <input className="border border-gray-300 rounded-lg px-3 py-2" placeholder="Skin Type" value={assessment.skin_type} onChange={(e) => setAssessment({ ...assessment, skin_type: e.target.value })} />
                        <input className="border border-gray-300 rounded-lg px-3 py-2" placeholder="Temperature Preference" value={assessment.temperature_preference} onChange={(e) => setAssessment({ ...assessment, temperature_preference: e.target.value })} />
                        <input className="border border-gray-300 rounded-lg px-3 py-2" placeholder="Bowel Pattern" value={assessment.bowel_pattern} onChange={(e) => setAssessment({ ...assessment, bowel_pattern: e.target.value })} />
                        <input className="border border-gray-300 rounded-lg px-3 py-2 md:col-span-2" placeholder="Current Vikriti (optional)" value={assessment.vikriti} onChange={(e) => setAssessment({ ...assessment, vikriti: e.target.value })} />
                    </div>

                    {prediction && (
                        <div className="mt-4 rounded-lg bg-green-50 border border-green-200 px-4 py-3 text-sm text-green-800">
                            Predicted Prakriti: <strong>{prediction.predicted_prakriti}</strong> (confidence {Math.round(prediction.confidence_score * 100)}%)
                        </div>
                    )}

                    <div className="mt-4 flex gap-3">
                        <button onClick={handlePredictPrakriti} className="px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700">
                            Predict with ML
                        </button>
                        <button onClick={handleSaveClinicalProfile} disabled={saving} className="px-4 py-2 bg-green-600 text-white rounded-lg hover:bg-green-700 disabled:opacity-60">
                            {saving ? "Saving..." : "Save to Patient"}
                        </button>
                    </div>
                </div>
            </div>
        </div>
    );
}
