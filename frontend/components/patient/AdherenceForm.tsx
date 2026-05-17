"use client";

import { useState } from "react";
import { Save, CheckCircle } from "lucide-react";
import { api } from "@/lib/api";
import { useAuth } from "@/contexts/AuthContext";
import { BackendReconnectCard } from "@/components/shared/BackendReconnectCard";

export function AdherenceForm() {
    const { loading: authLoading, hasBackendToken, role } = useAuth();
    const [saved, setSaved] = useState(false);
    const [saving, setSaving] = useState(false);
    const [error, setError] = useState<string | null>(null);
    const [form, setForm] = useState({
        date: new Date().toISOString().split("T")[0],
        waterIntake: "2",
        bowelMovement: "Normal",
        mood: "Good",
        sleepQuality: "7",
        notes: "",
    });

    if (!authLoading && role === "patient" && !hasBackendToken) {
        return <BackendReconnectCard role="patient" className="max-w-2xl" />;
    }

    const handleSubmit = async (e: React.FormEvent) => {
        e.preventDefault();
        setSaving(true);
        setError(null);
        setSaved(false);
        try {
            await api.createAdherenceLog({
                date: form.date,
                water_intake: parseFloat(form.waterIntake) || 0,
                bowel_movement: form.bowelMovement,
                mood: form.mood,
                sleep_quality: parseInt(form.sleepQuality) || 7,
                notes: form.notes || undefined,
            });
            setSaved(true);
        } catch (err: any) {
            setError(err.message || "Failed to save log");
        } finally {
            setSaving(false);
        }
    };

    return (
        <div className="space-y-6">
            <h1 className="text-2xl font-bold text-gray-900">Log Adherence</h1>

            {saved && (
                <div className="flex items-center gap-2 p-3 bg-green-50 text-green-700 rounded-lg border border-green-200">
                    <CheckCircle size={18} />
                    Adherence log saved successfully!
                </div>
            )}
            {error && (
                <div className="p-3 bg-red-50 text-red-700 rounded-lg border border-red-200">
                    {error}
                </div>
            )}

            <div className="bg-white p-6 rounded-xl shadow-sm border border-gray-200">
                <form onSubmit={handleSubmit} className="space-y-6">
                    <div>
                        <label className="block text-sm font-medium text-gray-700">Date</label>
                        <input
                            type="date"
                            className="mt-1 block w-full border border-gray-300 rounded-md shadow-sm py-2 px-3 focus:outline-none focus:ring-green-500 focus:border-green-500"
                            value={form.date}
                            onChange={(e) => setForm({ ...form, date: e.target.value })}
                        />
                    </div>

                    <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                        <div>
                            <label className="block text-sm font-medium text-gray-700">Water Intake (Liters)</label>
                            <input
                                type="number"
                                step="0.1"
                                className="mt-1 block w-full border border-gray-300 rounded-md shadow-sm py-2 px-3 focus:outline-none focus:ring-green-500 focus:border-green-500"
                                value={form.waterIntake}
                                onChange={(e) => setForm({ ...form, waterIntake: e.target.value })}
                            />
                        </div>
                        <div>
                            <label className="block text-sm font-medium text-gray-700">Bowel Movement</label>
                            <select
                                className="mt-1 block w-full border border-gray-300 rounded-md shadow-sm py-2 px-3 focus:outline-none focus:ring-green-500 focus:border-green-500"
                                value={form.bowelMovement}
                                onChange={(e) => setForm({ ...form, bowelMovement: e.target.value })}
                            >
                                <option>Normal</option>
                                <option>Constipated</option>
                                <option>Loose</option>
                                <option>Irregular</option>
                            </select>
                        </div>
                        <div>
                            <label className="block text-sm font-medium text-gray-700">Mood</label>
                            <select
                                className="mt-1 block w-full border border-gray-300 rounded-md shadow-sm py-2 px-3 focus:outline-none focus:ring-green-500 focus:border-green-500"
                                value={form.mood}
                                onChange={(e) => setForm({ ...form, mood: e.target.value })}
                            >
                                <option>Good</option>
                                <option>Anxious</option>
                                <option>Lethargic</option>
                                <option>Irritable</option>
                            </select>
                        </div>
                        <div>
                            <label className="block text-sm font-medium text-gray-700">Sleep Quality (1-10)</label>
                            <input
                                type="number"
                                min="1"
                                max="10"
                                className="mt-1 block w-full border border-gray-300 rounded-md shadow-sm py-2 px-3 focus:outline-none focus:ring-green-500 focus:border-green-500"
                                value={form.sleepQuality}
                                onChange={(e) => setForm({ ...form, sleepQuality: e.target.value })}
                            />
                        </div>
                    </div>

                    <div>
                        <label className="block text-sm font-medium text-gray-700">Notes / Symptoms</label>
                        <textarea
                            rows={3}
                            className="mt-1 block w-full border border-gray-300 rounded-md shadow-sm py-2 px-3 focus:outline-none focus:ring-green-500 focus:border-green-500"
                            placeholder="Any changes in symptoms or digestion?"
                            value={form.notes}
                            onChange={(e) => setForm({ ...form, notes: e.target.value })}
                        />
                    </div>

                    <button
                        type="submit"
                        disabled={saving}
                        className="w-full flex justify-center py-2 px-4 border border-transparent rounded-md shadow-sm text-sm font-medium text-white bg-green-600 hover:bg-green-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-green-500 disabled:opacity-50"
                    >
                        <Save size={20} className="mr-2" />
                        {saving ? "Saving..." : "Save Daily Log"}
                    </button>
                </form>
            </div>
        </div>
    );
}
