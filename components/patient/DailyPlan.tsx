"use client";

import { useState, useEffect } from "react";
import { CheckCircle, Circle, Coffee, Sun } from "lucide-react";
import { clsx } from "clsx";
import { api, DailyPlanMeal } from "@/lib/api";
import { useAuth } from "@/contexts/AuthContext";
import { BackendReconnectCard } from "@/components/shared/BackendReconnectCard";

type Meal = DailyPlanMeal & { done: boolean };

export function DailyPlan() {
    const [meals, setMeals] = useState<Meal[]>([]);
    const [loading, setLoading] = useState(true);
    const { loading: authLoading, hasBackendToken, role } = useAuth();

    useEffect(() => {
        if (authLoading || !hasBackendToken || role !== "patient") return;

        const load = async () => {
            try {
                setLoading(true);
                const data = await api.getDailyPlan();
                setMeals(data.meals.map(m => ({ ...m, done: false })));
            } catch {
                setMeals([]);
            } finally {
                setLoading(false);
            }
        };
        load();
    }, [authLoading, hasBackendToken, role]);

    if (!authLoading && role === "patient" && !hasBackendToken) {
        return <BackendReconnectCard role="patient" className="max-w-2xl" />;
    }

    const toggleMeal = (id: number) => {
        setMeals(meals.map(m => m.id === id ? { ...m, done: !m.done } : m));
    };

    const completedCount = meals.filter(m => m.done).length;
    const progress = meals.length ? Math.round((completedCount / meals.length) * 100) : 0;
    const today = new Date().toLocaleDateString("en-IN", { weekday: "long", day: "numeric", month: "short", year: "numeric", timeZone: "Asia/Kolkata" });
    const hasPlan = meals.length > 0;

    return (
        <div className="space-y-6">
            <div className="flex flex-wrap items-center justify-between gap-3">
                <div>
                    <h1 className="text-2xl font-bold text-gray-900">Today&apos;s Plan</h1>
                    <p className="text-gray-500">{today}</p>
                </div>
                {/* PENDING: backend — restore when adherence API is ready */}
                <div className="text-right">
                    <div className="text-2xl font-bold text-green-600">{progress}%</div>
                    <div className="text-xs text-gray-500">Completed</div>
                </div>
            </div>

            <div className="bg-white rounded-xl shadow-sm border border-gray-200 overflow-hidden">
                <div className="p-4 border-b bg-gray-50 flex flex-wrap justify-between items-center gap-2">
                    <h2 className="font-semibold text-gray-700">Daily Intake</h2>
                    <div className="flex flex-wrap gap-3 text-sm text-gray-600">
                        <span>🔥 {hasPlan ? `${1500 + completedCount * 10} kcal` : "Awaiting plan"}</span>
                        <span>🥗 Dosha safe</span>
                    </div>
                </div>

                {loading ? (
                    <div className="p-6 text-center text-gray-500">Loading your daily plan...</div>
                ) : hasPlan ? (
                    <div className="divide-y divide-gray-100">
                        {meals.map((meal) => (
                            <div key={meal.id} className="p-4 flex items-center gap-4 hover:bg-gray-50 transition">
                                <button
                                    onClick={() => toggleMeal(meal.id)}
                                    className={clsx("flex-shrink-0 transition-colors", meal.done ? "text-green-600" : "text-gray-300 hover:text-green-500")}
                                >
                                    {meal.done ? <CheckCircle size={24} /> : <Circle size={24} />}
                                </button>

                                <div className="flex-1">
                                    <div className="flex justify-between">
                                        <span className={clsx("font-medium", meal.done ? "text-gray-400 line-through" : "text-gray-900")}>
                                            {meal.text}
                                        </span>
                                        <span className="text-sm text-gray-500">{meal.time}</span>
                                    </div>
                                    <div className="flex gap-2 mt-1">
                                        <span className="text-xs font-semibold text-gray-500 uppercase tracking-wider">{meal.type}</span>
                                        {meal.tags.map(tag => (
                                            <span key={tag} className="text-xs bg-green-50 text-green-700 px-2 rounded-full border border-green-100">
                                                {tag}
                                            </span>
                                        ))}
                                    </div>
                                </div>
                            </div>
                        ))}
                    </div>
                ) : (
                    <div className="p-6 text-center text-gray-500">
                        No diet plan assigned yet. Once your doctor links your code and prescribes a plan, meals will appear
                        here automatically.
                    </div>
                )}
            </div>

            {/* PENDING: backend — restore when adherence API is ready */}
            <div className="grid grid-cols-2 gap-4">
                <div className="bg-blue-50 p-4 rounded-xl border border-blue-100 flex items-center gap-3">
                    <div className="bg-blue-100 p-2 rounded-full text-blue-600">
                        <Coffee size={20} />
                    </div>
                    <div>
                        <div className="text-sm text-gray-500">Water Intake</div>
                        <div className="font-bold text-gray-900">1.2 / 2.5 L</div>
                    </div>
                </div>
                <div className="bg-yellow-50 p-4 rounded-xl border border-yellow-100 flex items-center gap-3">
                    <div className="bg-yellow-100 p-2 rounded-full text-yellow-600">
                        <Sun size={20} />
                    </div>
                    <div>
                        <div className="text-sm text-gray-500">Surya Namaskar</div>
                        <div className="font-bold text-gray-900">5 Rounds (Done)</div>
                    </div>
                </div>
            </div>
        </div>
    );
}
