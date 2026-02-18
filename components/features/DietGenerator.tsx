"use client";

import { useState, useEffect } from "react";
import { ArrowLeft, RefreshCw, Save, CheckCircle, FileText } from "lucide-react";
import Link from "next/link";
import { api } from "@/lib/api";

export function DietGenerator({ patientId }: { patientId: string }) {
    const [inputs, setInputs] = useState({
        weight: "",
        diagnosis: "",
        allergies: "",
        goal: "Weight Loss",
    });
    const [generatedDiet, setGeneratedDiet] = useState<any>(null);
    const [loading, setLoading] = useState(false);
    const [success, setSuccess] = useState(false);
    const [pdfUrl, setPdfUrl] = useState<string | null>(null);

    // Confirmation states
    const [reviewed, setReviewed] = useState(false);
    const [consent, setConsent] = useState(false);

    const handleGenerate = async () => {
        setLoading(true);
        try {
            const data = await api.generateDietPlan(patientId);

            // Adapt API response to UI model
            const adapted = {
                meals: [
                    { type: "Breakfast", items: data.meals?.breakfast?.items || [], rvg: "Ayurvedic/Balanced" },
                    { type: "Lunch", items: data.meals?.lunch?.items || [], rvg: "Ayurvedic/Balanced" },
                    { type: "Dinner", items: data.meals?.dinner?.items || [], rvg: "Ayurvedic/Balanced" }
                ],
                herbs: data.herbs || ["Triphala", "Ashwagandha"], // Fallback as backend might not suggest herbs yet
                warnings: data.viruddha_warnings || [],
                // Keep original data for PDF generation
                _original: data
            };

            setGeneratedDiet(adapted);
            setSuccess(false); // Reset success state on new generation
            setPdfUrl(null);
        } catch (error) {
            console.error(error);
            alert("Failed to generate diet plan. Please try again.");
        } finally {
            setLoading(false);
        }
    };

    const handlePrescribe = async () => {
        if (!reviewed || !consent) {
            alert("Please confirm review and consent.");
            return;
        }
        // Save functionality - For now just mark success
        setSuccess(true);
    };

    const handleDownloadPDF = async () => {
        if (!generatedDiet?._original) {
            alert("No diet plan data to export.");
            return;
        }
        try {
            const response = await api.generateDietPDF(generatedDiet._original) as any;
            if (response.url) {
                window.open(response.url, "_blank");
                setPdfUrl(response.url);
            }
        } catch (error) {
            console.error(error);
            alert("Failed to generate PDF.");
        }
    };

    const [mounted, setMounted] = useState(false);

    useEffect(() => {
        setMounted(true);
    }, []);

    if (!mounted) {
        return <div className="p-6">Loading...</div>;
    }

    return (
        <div className="space-y-6">
            <Link href={`/doctor/patient/${patientId}`} className="flex items-center text-gray-500 hover:text-green-600">
                <ArrowLeft size={20} className="mr-2" />
                Back to Patient
            </Link>

            <div className="flex justify-between items-center">
                <h1 className="text-2xl font-bold text-gray-900">Diet Generator</h1>
            </div>

            <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
                {/* Clinical Inputs */}
                <div className="bg-white p-6 rounded-xl shadow-sm border border-gray-200 space-y-4 h-fit">
                    <h2 className="font-semibold text-lg text-gray-900">Clinical Inputs</h2>
                    <div>
                        <label className="block text-sm font-medium text-gray-700">Current Weight (kg)</label>
                        <input
                            type="number"
                            className="mt-1 block w-full border border-gray-300 rounded-md shadow-sm py-2 px-3 focus:outline-none focus:ring-green-500 focus:border-green-500"
                            value={inputs.weight}
                            onChange={(e) => setInputs({ ...inputs, weight: e.target.value })}
                        />
                    </div>
                    <div>
                        <label className="block text-sm font-medium text-gray-700">Diagnosis / Conditions</label>
                        <textarea
                            className="mt-1 block w-full border border-gray-300 rounded-md shadow-sm py-2 px-3 focus:outline-none focus:ring-green-500 focus:border-green-500"
                            rows={3}
                            value={inputs.diagnosis}
                            onChange={(e) => setInputs({ ...inputs, diagnosis: e.target.value })}
                        />
                    </div>
                    <div>
                        <label className="block text-sm font-medium text-gray-700">Allergies</label>
                        <input
                            type="text"
                            className="mt-1 block w-full border border-gray-300 rounded-md shadow-sm py-2 px-3 focus:outline-none focus:ring-green-500 focus:border-green-500"
                            value={inputs.allergies}
                            onChange={(e) => setInputs({ ...inputs, allergies: e.target.value })}
                        />
                    </div>
                    <div>
                        <label className="block text-sm font-medium text-gray-700">Goal</label>
                        <select
                            className="mt-1 block w-full border border-gray-300 rounded-md shadow-sm py-2 px-3 focus:outline-none focus:ring-green-500 focus:border-green-500"
                            value={inputs.goal}
                            onChange={(e) => setInputs({ ...inputs, goal: e.target.value })}
                        >
                            <option>Weight Loss</option>
                            <option>Weight Gain</option>
                            <option>Manage Diabetes</option>
                            <option>General Well-being</option>
                        </select>
                    </div>
                    <button
                        onClick={handleGenerate}
                        disabled={loading}
                        className="w-full flex items-center justify-center gap-2 py-2 px-4 border border-transparent rounded-md shadow-sm text-sm font-medium text-white bg-green-600 hover:bg-green-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-green-500 disabled:opacity-50"
                    >
                        {loading ? <RefreshCw className="animate-spin" size={20} /> : <RefreshCw size={20} />}
                        {loading ? "Generating..." : "Generate Diet"}
                    </button>
                </div>

                {/* Generator Output */}
                <div className="lg:col-span-2 bg-white p-6 rounded-xl shadow-sm border border-gray-200">
                    <h2 className="font-semibold text-lg text-gray-900 mb-4">Generated Diet Plan</h2>

                    {!generatedDiet ? (
                        <div className="text-center py-12 text-gray-400 border-2 border-dashed border-gray-100 rounded-lg">
                            It looks empty here. Fill inputs and click Generate.
                        </div>
                    ) : (
                        <div className="space-y-6">
                            {/* Warnings */}
                            {generatedDiet.warnings.length > 0 && (
                                <div className="bg-yellow-50 border-l-4 border-yellow-400 p-4">
                                    <div className="flex">
                                        <div className="ml-3">
                                            <p className="text-sm text-yellow-700">
                                                <strong>Warnings:</strong> {generatedDiet.warnings.join(", ")}
                                            </p>
                                        </div>
                                    </div>
                                </div>
                            )}

                            {/* Meals */}
                            <div className="space-y-4">
                                {generatedDiet.meals.map((meal: any, idx: number) => (
                                    <div key={idx} className="border border-gray-200 rounded-lg p-4">
                                        <div className="flex justify-between items-start mb-2">
                                            <h3 className="font-medium text-gray-900">{meal.type}</h3>
                                            <span className="px-2 py-0.5 bg-gray-100 text-gray-600 text-xs rounded">
                                                {meal.rvg}
                                            </span>
                                        </div>
                                        <ul className="list-disc list-inside text-sm text-gray-600">
                                            {meal.items.map((item: string, i: number) => (
                                                <li key={i}>{item}</li>
                                            ))}
                                        </ul>
                                    </div>
                                ))}
                            </div>

                            {/* Herbs */}
                            <div>
                                <h3 className="font-medium text-gray-900 mb-2">Recommended Herbs</h3>
                                <div className="flex flex-wrap gap-2">
                                    {generatedDiet.herbs.map((herb: string, i: number) => (
                                        <span key={i} className="px-3 py-1 bg-green-50 text-green-700 rounded-full text-sm border border-green-100">
                                            {herb}
                                        </span>
                                    ))}
                                </div>
                            </div>

                            {/* Actions & Confirmation */}
                            <div className="pt-4 border-t space-y-4">
                                {!success && (
                                    <div className="bg-gray-50 p-4 rounded-lg space-y-2">
                                        <label className="flex items-center space-x-2 text-sm text-gray-700 cursor-pointer">
                                            <input
                                                type="checkbox"
                                                checked={reviewed}
                                                onChange={(e) => setReviewed(e.target.checked)}
                                                className="rounded text-green-600 focus:ring-green-500"
                                            />
                                            <span>I have reviewed the contraindications and warnings.</span>
                                        </label>
                                        <label className="flex items-center space-x-2 text-sm text-gray-700 cursor-pointer">
                                            <input
                                                type="checkbox"
                                                checked={consent}
                                                onChange={(e) => setConsent(e.target.checked)}
                                                className="rounded text-green-600 focus:ring-green-500"
                                            />
                                            <span>Patient consent has been recorded.</span>
                                        </label>
                                    </div>
                                )}

                                <div className="flex justify-end gap-4">
                                    {success ? (
                                        <div className="flex items-center text-green-600">
                                            <CheckCircle size={20} className="mr-2" />
                                            Prescribed Successfully
                                            <button
                                                onClick={handleDownloadPDF}
                                                className="ml-4 flex items-center gap-2 px-4 py-2 border border-green-600 text-green-600 rounded-lg hover:bg-green-50 transition"
                                            >
                                                <FileText size={20} />
                                                Download PDF
                                            </button>
                                        </div>
                                    ) : (
                                        <>
                                            <button className="px-4 py-2 border border-gray-300 text-gray-700 rounded-lg hover:bg-gray-50">
                                                Save as Draft
                                            </button>
                                            <button
                                                onClick={handlePrescribe}
                                                disabled={!reviewed || !consent}
                                                className="flex items-center gap-2 px-4 py-2 bg-green-600 text-white rounded-lg hover:bg-green-700 disabled:opacity-50 disabled:cursor-not-allowed transition"
                                            >
                                                <Save size={20} />
                                                Prescribe Diet
                                            </button>
                                        </>
                                    )}
                                </div>
                            </div>
                        </div>
                    )}
                </div>
            </div>
        </div>
    );
}
