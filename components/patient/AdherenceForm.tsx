"use client";

import { useState } from "react";
import { Save } from "lucide-react";

export function AdherenceForm() {
    const [form, setForm] = useState({
        date: new Date().toISOString().split("T")[0],
        waterIntake: "2",
        bowelMovement: "Normal",
        mood: "Good",
        sleepQuality: "7",
        notes: "",
    });

    const handleSubmit = (e: React.FormEvent) => {
        e.preventDefault();
        alert("Adherence Log Saved!");
    };

    return (
        <div className="space-y-6">
            <h1 className="text-2xl font-bold text-gray-900">Log Adherence</h1>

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
                        className="w-full flex justify-center py-2 px-4 border border-transparent rounded-md shadow-sm text-sm font-medium text-white bg-green-600 hover:bg-green-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-green-500"
                    >
                        <Save size={20} className="mr-2" />
                        Save Daily Log
                    </button>
                </form>
            </div>
        </div>
    );
}
