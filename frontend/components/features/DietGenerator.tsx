"use client";

import { useState, useEffect, useRef, useMemo } from "react";
import { createPortal } from "react-dom";
import {
    ArrowLeft, RefreshCw, Save, CheckCircle, FileText, AlertTriangle, Info,
    Flame, Droplets, Leaf, Zap, ChevronDown, ChevronUp, Activity, Apple,
    UtensilsCrossed, Moon, Sun, Sunrise, Shield, Heart, Scale, BarChart3,
    Search, Plus, X
} from "lucide-react";
import Link from "next/link";
import { api, Food } from "@/lib/api";
import { useAuth } from "@/contexts/AuthContext";
import { SEVERITY_ICON, VIRUDDHA_WARNING_TYPES, missingOverrideRationale, otherObservations, routeKgWarnings, severitySummary, splitKgSource } from "@/lib/warnings";

type SavedDietVersion = {
    version_id: string;
    version_number?: string | number;
    meal_plan?: Record<string, any>;
};

const MEAL_KEYS = ["breakfast", "lunch", "dinner"] as const;

/* ── Helpers ─────────────────────────────────────────────────────────── */

const DOSHA_COLORS: Record<string, { bg: string; text: string; border: string }> = {
    Vata: { bg: "bg-sky-50", text: "text-sky-700", border: "border-sky-200" },
    Pitta: { bg: "bg-red-50", text: "text-red-700", border: "border-red-200" },
    Kapha: { bg: "bg-emerald-50", text: "text-emerald-700", border: "border-emerald-200" },
};

const DOSHA_EFFECT_STYLES: Record<string, { bg: string; text: string; icon: typeof Leaf }> = {
    Pacifies: { bg: "bg-green-100", text: "text-green-800", icon: Leaf },
    Aggravates: { bg: "bg-red-100", text: "text-red-800", icon: Flame },
    Neutral: { bg: "bg-gray-100", text: "text-gray-600", icon: Scale },
};

const MEAL_ICONS: Record<string, typeof Sun> = {
    Breakfast: Sunrise,
    Lunch: Sun,
    Dinner: Moon,
};

const CATEGORY_GROUP_COLORS: Record<string, string> = {
    PRIMARY: "bg-amber-100 text-amber-800",
    PROTEIN: "bg-blue-100 text-blue-800",
    VEGETABLE: "bg-green-100 text-green-800",
    FRUIT: "bg-pink-100 text-pink-800",
    CONDIMENT: "bg-purple-100 text-purple-800",
    DAIRY: "bg-cyan-100 text-cyan-800",
};

const ATWATER_NOTE = "Stated kcal differs from 4×protein + 4×carbs + 9×fat by more than 15%: the source nutrient row is implausible (AUDIT.md D1).";

function AtwaterFlag({ ok, atwater }: { ok?: boolean; atwater?: number }) {
    if (ok !== false) return null;
    return (
        <span title={`${ATWATER_NOTE} Macros imply ≈${Math.round(atwater ?? 0)} kcal.`} className="px-1.5 py-0.5 rounded bg-red-50 text-red-700 border border-red-200 text-[10px] font-medium cursor-help">
            kcal ≠ macros
        </span>
    );
}

function RationaleField({ value, onChange }: { value: string; onChange: (v: string) => void }) {
    return (
        <textarea
            required
            rows={2}
            value={value}
            onChange={(e) => onChange(e.target.value)}
            placeholder="Clinical rationale for this override (required)"
            aria-label="Clinical rationale for this override"
            className={`mt-1 w-64 max-w-full rounded border px-2 py-1 text-xs text-gray-800 ${value.trim() ? "border-gray-300" : "border-red-400"}`}
        />
    );
}

function ScoreBar({ value, max = 1, color = "bg-green-500" }: { value: number; max?: number; color?: string }) {
    const pct = Math.min(Math.max((value / max) * 100, 0), 100);
    return (
        <div className="w-full h-2 bg-gray-200 rounded-full overflow-hidden">
            <div className={`h-full rounded-full transition-all ${color}`} style={{ width: `${pct}%` }} />
        </div>
    );
}

function MacroRing({ label, value, unit, color }: { label: string; value: number; unit: string; color: string }) {
    return (
        <div className="flex flex-col items-center">
            <div className={`w-14 h-14 rounded-full border-4 ${color} flex items-center justify-center`}>
                <span className="text-sm font-bold text-gray-900">{Math.round(value)}</span>
            </div>
            <span className="text-xs text-gray-500 mt-1">{label}</span>
            <span className="text-[10px] text-gray-400">{unit}</span>
        </div>
    );
}

// What /diet/generate actually runs (backend/app/services/diet/generator.py). The 22+6 clinical-constraint
// engine is not in this path (AUDIT.md E2), so it is not named here.
export const PIPELINE_DESCRIPTION =
    "Generated from the stored Prakriti: Pathya–Apathya pre-filter → dosha, Viruddha, Pathya and knowledge-graph rule engines → seven-signal composite score (ML model 48%) → meal assembly.";

// One-line definitions (formulas: backend/app/services/diet/scorer.py, AUDIT.md Issue 3c).
const DIET_CONFIDENCE_DEF =
    "Plan-level score, 0–100%: 0.35·(composite avg+1)/2 + 0.25·(KG avg+1)/2 + 0.15·viruddha pair safety + 0.15·calorie adequacy + 0.10·meal balance; capped at 49% if the calorie floor is missed, and scaled down when items are removed.";
const PLAN_CHECK_DEFS: Record<string, string> = {
    composite_avg: "Mean per-food composite score of the selected foods, raw scale −1…+1 (not a percentage). Enters Diet Confidence as (value+1)/2.",
    viruddha_safety: "1 − mean incompatible-pair penalty per food. Counts viruddha pairs only; virya (potency) conflicts appear as warnings, not here.",
    calorie_adequacy: "Daily kcal vs the dosha calorie target range: 100% inside the range, lower when under or over.",
    balance_score: "Meal structure: each meal with a staple (+0.33) and a protein or vegetable (+0.17).",
    kg_avg: "Mean value of the knowledge-graph signal over the selected foods, raw scale −1…+1 (0 = no KG evidence). It is a signal value, not coverage. Enters Diet Confidence as (value+1)/2.",
};

function ConfidenceMeter({ score, level }: { score: number; level: string }) {
    const pct = Math.round(score * 100);
    const color = pct >= 70 ? "text-green-600" : pct >= 50 ? "text-amber-600" : "text-red-600";
    const ringColor = pct >= 70 ? "border-green-400" : pct >= 50 ? "border-amber-400" : "border-red-400";
    return (
        <div className="flex items-center gap-3">
            <div className={`w-16 h-16 rounded-full border-4 ${ringColor} flex items-center justify-center`}>
                <span className={`text-lg font-bold ${color}`}>{pct}%</span>
            </div>
            <div>
                <div className="text-sm font-semibold text-gray-700 flex items-center gap-1">
                    Diet Confidence
                    <span title={DIET_CONFIDENCE_DEF} aria-label={DIET_CONFIDENCE_DEF} className="cursor-help text-gray-400"><Info size={12} /></span>
                </div>
                <div className={`text-xs font-medium ${color}`}>{level}</div>
            </div>
        </div>
    );
}

export function DietGenerator({ patientId }: { patientId: string }) {
    const { hasBackendToken } = useAuth();
    const [generatedDiet, setGeneratedDiet] = useState<any>(null);
    const [patientInfo, setPatientInfo] = useState<any>(null);
    const [patientLoading, setPatientLoading] = useState(true);
    const [loading, setLoading] = useState(false);
    const [jobStatus, setJobStatus] = useState<string | null>(null);
    const [success, setSuccess] = useState(false);
    const [pdfUrl, setPdfUrl] = useState<string | null>(null);
    const [doctorNotes, setDoctorNotes] = useState("");

    // Foods dataset for manual additions
    const [foods, setFoods] = useState<Food[]>([]);
    const [foodsLoading, setFoodsLoading] = useState(false);
    const [foodsError, setFoodsError] = useState<string | null>(null);
    const [foodSearchQuery, setFoodSearchQuery] = useState<Record<number, string>>({});
    const [showFoodDropdown, setShowFoodDropdown] = useState<Record<number, boolean>>({});
    const [dropdownPos, setDropdownPos] = useState<Record<number, { top: number; left: number; width: number }>>({});
    const inputRefs = useRef<Record<number, HTMLInputElement | null>>({});
    const portalRef = useRef<HTMLDivElement | null>(null);

    // Confirmation states
    const [reviewed, setReviewed] = useState(false);
    const [consent, setConsent] = useState(false);
    const [overriddenKgWarnings, setOverriddenKgWarnings] = useState<Record<number, boolean>>({});
    const [overriddenViruddhaWarnings, setOverriddenViruddhaWarnings] = useState<Record<number, boolean>>({});
    // Clinical rationale per override, keyed "kg-<idx>" / "viruddha-<idx>". Required by the backend (AUDIT.md E3).
    const [overrideReasons, setOverrideReasons] = useState<Record<string, string>>({});
    const setReason = (key: string, value: string) => setOverrideReasons((prev) => ({ ...prev, [key]: value }));

    // Collapsible states for scoring details
    const [expandedScores, setExpandedScores] = useState<Record<string, boolean>>({});

    const toggleScoreExpand = (key: string) =>
        setExpandedScores((prev) => ({ ...prev, [key]: !prev[key] }));

    const handleGenerate = async () => {
        if (!patientInfo?.prakriti) {
            alert("Patient Prakriti Not Assessed");
            return;
        }
        setLoading(true);
        setJobStatus("pending");
        try {
            const { job_id } = await api.generateDietPlan(patientId);

            // Poll until complete or failed (max ~10 min)
            let data: any = null;
            const maxAttempts = 120;
            for (let i = 0; i < maxAttempts; i++) {
                await new Promise((r) => setTimeout(r, 5000));
                const job = await api.getDietJob(job_id);
                setJobStatus(job.status);
                if (job.status === "complete") {
                    data = job.result;
                    break;
                }
                if (job.status === "failed") {
                    throw new Error(job.error || "Diet plan generation failed.");
                }
            }
            if (!data) throw new Error("Generation timed out. Please try again.");

            const mealKeys = ["breakfast", "lunch", "dinner"] as const;
            const mealLabels = { breakfast: "Breakfast", lunch: "Lunch", dinner: "Dinner" };

            const mealData = mealKeys.map((key) => ({
                type: mealLabels[key],
                items: data.meals?.[key]?.items || [],
                itemScores: data.meals?.[key]?.item_scores || [],
                calories: data.meals?.[key]?.calories || 0,
                effectiveCalories: data.meals?.[key]?.effective_calories || 0,
                macros: data.meals?.[key]?.macros || {},
                effectiveMacros: data.meals?.[key]?.effective_macros || {},
                groupComposition: data.meals?.[key]?.group_composition || {},
                whyThisMeal: data.meals?.[key]?.why_this_meal || "",
                _atwaterOk: data.meals?.[key]?.atwater_ok,
                _atwaterKcal: data.meals?.[key]?.atwater_kcal,
            }));

            const adapted = {
                meals: mealData,
                herbs: data.herbs || ["Triphala", "Ashwagandha"],
                warnings: data.viruddha_warnings || [],
                kgWarnings: data.kg_warnings || [],
                structuredWarnings: data.structured_warnings || [],
                dietConfidence: data.diet_confidence,
                confidenceLevel: data.confidence_level,
                prakriti: data.prakriti,
                dominantDoshas: data.dominant_doshas || [],
                dietPlanId: data.diet_plan_id,
                versionId: data.version_id,
                versionNumber: data.version_number,
                nutritionalSummary: data.nutritional_summary || {},
                ayurvedicAnalysis: data.ayurvedic_analysis || {},
                dietaryGuidance: data.dietary_guidance || {},
                disclaimer: data.disclaimer || "",
                // Per-food exclusions with reasons. The live engine does not emit these yet (AUDIT.md E5, D-4).
                excludedFoods: Array.isArray(data.excluded_foods) ? data.excluded_foods : [],
                _original: data,
            };

            setGeneratedDiet(adapted);
            setOverriddenKgWarnings({});
            setOverriddenViruddhaWarnings({});
            setOverrideReasons({});
            setExpandedScores({});
            setSuccess(false);
            setPdfUrl(null);
        } catch (error: any) {
            console.error(error);
            alert(error?.message || "Failed to generate diet plan. Please try again.");
        } finally {
            setLoading(false);
            setJobStatus(null);
        }
    };

    const buildSavePayload = () => {
        if (!generatedDiet) return null;

        return {
            patient_id: patientId,
            original_plan_id: generatedDiet.dietPlanId,
            source_version_id: generatedDiet.versionId,
            meals: {
                breakfast: generatedDiet.meals?.[0]?.items || [],
                lunch: generatedDiet.meals?.[1]?.items || [],
                dinner: generatedDiet.meals?.[2]?.items || [],
            },
            overrides: {
                kg: (generatedDiet.kgWarnings || []).map((_: any, idx: number) => ({
                    index: idx,
                    overridden: Boolean(overriddenKgWarnings[idx]),
                    reason: overriddenKgWarnings[idx] ? (overrideReasons[`kg-${idx}`] || "").trim() : undefined,
                })),
                viruddha: (generatedDiet.warnings || []).map((_: any, idx: number) => ({
                    index: idx,
                    overridden: Boolean(overriddenViruddhaWarnings[idx]),
                    reason: overriddenViruddhaWarnings[idx] ? (overrideReasons[`viruddha-${idx}`] || "").trim() : undefined,
                })),
            },
            doctor_notes: doctorNotes || undefined,
        };
    };

    const missingRationale = missingOverrideRationale(overriddenKgWarnings, overriddenViruddhaWarnings, overrideReasons);

    // Show what was saved: the server recomputes items and totals after an edit.
    const applySaved = (saved: SavedDietVersion) => {
        const plan = saved.meal_plan || {};
        setPdfUrl(null);
        // Override ticks are keyed by position, and the saved lists no longer hold the overridden ones.
        setOverriddenKgWarnings({});
        setOverriddenViruddhaWarnings({});
        setOverrideReasons({});
        setGeneratedDiet((prev: any) => ({
            ...prev,
            savedVersion: saved,
            versionId: saved.version_id,
            warnings: plan.viruddha_warnings || [],
            kgWarnings: plan.kg_warnings || [],
            structuredWarnings: plan.structured_warnings || [],
            _saved: { ...prev._original, ...plan },
            nutritionalSummary: plan.nutritional_summary || {},
            meals: prev.meals.map((meal: any, i: number) => {
                const m = plan.meals?.[MEAL_KEYS[i]] || {};
                return {
                    ...meal,
                    items: m.items || [],
                    itemScores: m.item_scores || [],
                    extraItems: [],
                    calories: 0,
                    effectiveCalories: m.effective_calories || 0,
                    macros: {},
                    effectiveMacros: m.effective_macros || {},
                    groupComposition: m.group_composition || {},
                    _atwaterOk: m.atwater_ok,
                    _atwaterKcal: m.atwater_kcal,
                };
            }),
        }));
    };

    const hasUnsavedEdits = () => {
        const source = generatedDiet?._saved ?? generatedDiet?._original;
        return MEAL_KEYS.some((key, i) =>
            JSON.stringify(generatedDiet?.meals?.[i]?.items || []) !== JSON.stringify(source?.meals?.[key]?.items || []));
    };

    const handlePrescribe = async () => {
        if (missingRationale) {
            alert("Every override needs a clinical rationale.");
            return;
        }
        if (!reviewed || !consent) {
            alert("Please confirm review and consent.");
            return;
        }
        if (!generatedDiet?.dietPlanId) {
            alert("No generated plan available to save.");
            return;
        }

        try {
            const payload = buildSavePayload();
            if (!payload) return;
            const saved = await api.saveEditedDietPlan(payload as any) as SavedDietVersion;
            applySaved(saved);
            setSuccess(true);
        } catch (error) {
            console.error(error);
            alert(error instanceof Error ? error.message : "Failed to save edited clinical plan.");
        }
    };

    const handleSaveDraft = async () => {
        if (missingRationale) {
            alert("Every override needs a clinical rationale.");
            return;
        }
        if (!generatedDiet?.dietPlanId) {
            alert("No generated plan available to save.");
            return;
        }
        try {
            const payload = buildSavePayload();
            if (!payload) return;
            const saved = await api.saveEditedDietPlan(payload as any) as SavedDietVersion;
            applySaved(saved);
            alert(`Draft saved as ${saved.version_number ?? "new version"}`);
        } catch (error) {
            console.error(error);
            alert(error instanceof Error ? error.message : "Failed to save draft.");
        }
    };

    const handleDownloadPDF = async () => {
        if (!generatedDiet?._original) {
            alert("No diet plan data to export.");
            return;
        }
        if (hasUnsavedEdits()) {
            alert("Save the draft first, so the PDF matches your edits.");
            return;
        }
        try {
            const response = await api.generateDietPDF({ ...(generatedDiet._saved ?? generatedDiet._original), patient_id: patientId }) as any;
            const url = response.pdf_url || response.url;
            if (url) {
                const a = document.createElement("a");
                a.href = url;
                a.download = "diet-prescription.pdf";
                a.rel = "noopener noreferrer";
                document.body.appendChild(a);
                a.click();
                document.body.removeChild(a);
                setPdfUrl(url);
            }
        } catch (error) {
            console.error(error);
            alert("Failed to generate PDF.");
        }
    };

    const [mounted, setMounted] = useState(false);

    useEffect(() => {
        setMounted(true);
        if (!hasBackendToken) return;

        const loadPatient = async () => {
            try {
                const data = await api.getPatient(patientId);
                setPatientInfo(data);
            } catch (error) {
                console.error(error);
            } finally {
                setPatientLoading(false);
            }
        };
        loadPatient();
        const loadFoods = async () => {
            setFoodsLoading(true);
            setFoodsError(null);
            try {
                const data = await api.getFoods({ limit: 2000 });
                setFoods(data);
            } catch (error) {
                console.error(error);
                setFoodsError(error instanceof Error ? error.message : "Failed to load foods dataset");
            } finally {
                setFoodsLoading(false);
            }
        };
        loadFoods();
    }, [hasBackendToken]);

    const updateMealItem = (mealIndex: number, itemIndex: number, value: string) => {
        if (!generatedDiet) return;
        const nextMeals = [...generatedDiet.meals];
        nextMeals[mealIndex] = { ...nextMeals[mealIndex] };
        nextMeals[mealIndex].items = [...nextMeals[mealIndex].items];
        nextMeals[mealIndex].items[itemIndex] = value;
        setGeneratedDiet({ ...generatedDiet, meals: nextMeals });
    };

    const addMealItem = (mealIndex: number, foodName?: string) => {
        const candidate = (foodName ?? (foodSearchQuery[mealIndex] ?? "")).trim();
        if (!candidate) return;
        const foodData = foods.find((f) => f.name.toLowerCase() === candidate.toLowerCase());
        const extraEntry = foodData
            ? {
                  name: candidate,
                  // calories is stored as kcal/100g; default serving = 100g
                  calories: ((foodData.calories ?? 0) * 100) / 100,
                  protein:  ((foodData.protein  ?? 0) * 100) / 100,
                  carbs:    ((foodData.carbs    ?? 0) * 100) / 100,
                  fats:     ((foodData.fats     ?? 0) * 100) / 100,
                  fiber:    ((foodData.fiber    ?? 0) * 100) / 100,
              }
            : null;

        setGeneratedDiet((prev: any) => {
            if (!prev) return prev;
            return {
                ...prev,
                meals: prev.meals.map((meal: any, i: number) =>
                    i !== mealIndex
                        ? meal
                        : {
                              ...meal,
                              items: [...meal.items, candidate],
                              extraItems: extraEntry
                                  ? [...(meal.extraItems || []), extraEntry]
                                  : (meal.extraItems || []),
                          }
                ),
            };
        });
        setFoodSearchQuery((prev) => ({ ...prev, [mealIndex]: "" }));
        setShowFoodDropdown((prev) => ({ ...prev, [mealIndex]: false }));
    };

    const removeMealItem = (mealIndex: number, itemIndex: number) => {
        if (!generatedDiet) return;
        const nextMeals = [...generatedDiet.meals];
        nextMeals[mealIndex] = { ...nextMeals[mealIndex] };
        const meal = nextMeals[mealIndex];
        const scoreCount = meal.itemScores?.length ?? 0;
        if (itemIndex < scoreCount) {
            // Removing a generated item — strip it from both items and itemScores
            meal.itemScores = meal.itemScores.filter((_: any, idx: number) => idx !== itemIndex);
        } else {
            // Removing a manually added item — strip from extraItems
            const extraIdx = itemIndex - scoreCount;
            if (meal.extraItems) {
                meal.extraItems = meal.extraItems.filter((_: any, idx: number) => idx !== extraIdx);
            }
        }
        meal.items = meal.items.filter((_: string, idx: number) => idx !== itemIndex);
        setGeneratedDiet({ ...generatedDiet, meals: nextMeals });
    };

    const getFoodSearchResults = (mealIndex: number): Food[] => {
        const q = (foodSearchQuery[mealIndex] ?? "").trim().toLowerCase();
        if (!q) return foods.slice(0, 20);
        return foods.filter((f) => f.name.toLowerCase().includes(q)).slice(0, 20);
    };

    const openDropdown = (mealIdx: number) => {
        const input = inputRefs.current[mealIdx];
        if (!input) return;
        const rect = input.getBoundingClientRect();
        setDropdownPos((prev) => ({ ...prev, [mealIdx]: { top: rect.bottom + 4, left: rect.left, width: rect.width } }));
        setShowFoodDropdown((prev) => ({ ...prev, [mealIdx]: true }));
    };

    // Close dropdowns when clicking outside
    useEffect(() => {
        const handleClickOutside = (e: MouseEvent) => {
            const target = e.target as Node;
            const anyOpen = Object.keys(showFoodDropdown).some((k) => showFoodDropdown[Number(k)]);
            if (!anyOpen) return;
            const insideInput = Object.values(inputRefs.current).some((ref) => ref && ref.contains(target));
            const insidePortal = portalRef.current && portalRef.current.contains(target);
            if (!insideInput && !insidePortal) setShowFoodDropdown({});
        };
        document.addEventListener("mousedown", handleClickOutside);
        return () => document.removeEventListener("mousedown", handleClickOutside);
    }, [showFoodDropdown]);

    // Update portal position on scroll / resize
    useEffect(() => {
        const update = () => {
            const anyOpen = Object.keys(showFoodDropdown).some((k) => showFoodDropdown[Number(k)]);
            if (!anyOpen) return;
            setDropdownPos((prev) => {
                const next = { ...prev };
                Object.keys(showFoodDropdown).forEach((k) => {
                    const idx = Number(k);
                    if (!showFoodDropdown[idx]) return;
                    const input = inputRefs.current[idx];
                    if (!input) return;
                    const rect = input.getBoundingClientRect();
                    next[idx] = { top: rect.bottom + 4, left: rect.left, width: rect.width };
                });
                return next;
            });
        };
        window.addEventListener("scroll", update, true);
        window.addEventListener("resize", update);
        return () => {
            window.removeEventListener("scroll", update, true);
            window.removeEventListener("resize", update);
        };
    }, [showFoodDropdown]);

    const liveNutrition = useMemo(() => {
        if (!generatedDiet) return null;
        const nsBase = generatedDiet.nutritionalSummary || {};

        // Sum scored items' effective_calories (populated when scores have nutrient data)
        let scoredCal = 0, scoredProtein = 0, scoredCarbs = 0, scoredFats = 0, scoredFiber = 0;
        let hasScoreData = false;
        for (const meal of generatedDiet.meals) {
            for (const score of meal.itemScores || []) {
                if ((score.effective_calories ?? 0) > 0) hasScoreData = true;
                scoredCal     += score.effective_calories            || 0;
                scoredProtein += score.effective_macros?.protein     || 0;
                scoredCarbs   += score.effective_macros?.carbs       || 0;
                scoredFats    += score.effective_macros?.fats        || 0;
                scoredFiber   += score.effective_macros?.fiber       || 0;
            }
        }
        // Use backend-computed ns totals as base when itemScores lack effective_calories
        const baseCal     = hasScoreData ? scoredCal     : (nsBase.total_daily_calories    || 0);
        const baseProtein = hasScoreData ? scoredProtein : (nsBase.total_macros?.protein   || 0);
        const baseCarbs   = hasScoreData ? scoredCarbs   : (nsBase.total_macros?.carbs     || 0);
        const baseFats    = hasScoreData ? scoredFats    : (nsBase.total_macros?.fats      || 0);
        const baseFiber   = hasScoreData ? scoredFiber   : (nsBase.total_macros?.fiber     || 0);

        // Add manually appended extra items
        let extraCal = 0, extraProtein = 0, extraCarbs = 0, extraFats = 0, extraFiber = 0;
        for (const meal of generatedDiet.meals) {
            for (const extra of meal.extraItems || []) {
                extraCal     += extra.calories || 0;
                extraProtein += extra.protein  || 0;
                extraCarbs   += extra.carbs    || 0;
                extraFats    += extra.fats     || 0;
                extraFiber   += extra.fiber    || 0;
            }
        }
        return {
            calories: baseCal + extraCal,
            protein:  baseProtein + extraProtein,
            carbs:    baseCarbs   + extraCarbs,
            fats:     baseFats    + extraFats,
            fiber:    baseFiber   + extraFiber,
        };
    }, [generatedDiet]);

    const liveConfidence = useMemo(() => {
        if (!generatedDiet) return null;
        const base = generatedDiet.dietConfidence ?? 0;
        const origCount = generatedDiet._original?.meals
            ? Object.values(generatedDiet._original.meals as Record<string, any>)
                  .reduce((s: number, m: any) => s + (m?.item_scores?.length || 0), 0)
            : 0;
        if (!origCount) return base;
        const currentScored = generatedDiet.meals.reduce(
            (s: number, m: any) => s + (m.itemScores?.filter((x: any) => x.total_score !== undefined).length || 0), 0
        );
        return Math.max(0, Math.min(base * (currentScored / origCount), 1));
    }, [generatedDiet]);

    if (!mounted) {
        return <div className="p-6">Loading...</div>;
    }

    const ns = generatedDiet?.nutritionalSummary || {};
    const aa = generatedDiet?.ayurvedicAnalysis || {};
    const sb = aa.score_breakdown || {};
    const ws = aa.warning_summary || {};
    // Same filter and order as the backend's viruddha_warnings strings, so idx lines up.
    const viruddhaItems: any[] = (generatedDiet?.structuredWarnings || []).filter(
        (w: any) => VIRUDDHA_WARNING_TYPES.includes(w.type)
    );
    const kg = routeKgWarnings(generatedDiet?.kgWarnings || []);
    const observations = otherObservations(generatedDiet?.structuredWarnings || []);

    return (
        <div className="-m-8 flex flex-col" style={{ height: "100vh" }}>

            {/* ── Static header ── */}
            <div className="flex-shrink-0 px-8 py-4 bg-white border-b border-gray-200 shadow-sm">
                <Link href={`/doctor/patient/${patientId}`} className="flex items-center text-gray-500 hover:text-green-600 mb-2">
                    <ArrowLeft size={20} className="mr-2" />
                    Back to Patient
                </Link>
                <div className="flex justify-between items-center">
                    <div>
                        <h1 className="text-2xl font-bold text-gray-900">RasaCare Clinical Diet Planner</h1>
                        <p className="text-sm text-gray-500">Ayurveda-focused practice management and nutrient analysis workflow</p>
                    </div>
                </div>
            </div>

            {/* ── Dual-scroll body ── */}
            <div className="flex flex-1 min-h-0 overflow-hidden">
                {/* Clinical panel — independent scroll */}
                <div className="w-80 flex-shrink-0 overflow-y-auto border-r border-gray-200 bg-white p-6 space-y-4">
                    <h2 className="font-semibold text-lg text-gray-900">Clinical Inputs</h2>
                    <div className="rounded-lg border border-gray-200 p-3 bg-gray-50">
                        <div className="text-xs uppercase tracking-wide text-gray-500">Stored Prakriti (Source of Truth)</div>
                        {patientLoading ? (
                            <div className="text-sm text-gray-500 mt-1">Loading patient profile...</div>
                        ) : patientInfo?.prakriti ? (
                            <>
                                <div className="flex items-center gap-2 mt-1">
                                    {(generatedDiet?.dominantDoshas || [patientInfo.prakriti]).map((d: string) => {
                                        const dc = DOSHA_COLORS[d] || { bg: "bg-gray-50", text: "text-gray-700", border: "border-gray-200" };
                                        return (
                                            <span key={d} className={`inline-flex items-center gap-1 px-2.5 py-1 rounded-full text-sm font-semibold border ${dc.bg} ${dc.text} ${dc.border}`}>
                                                <Activity size={14} />
                                                {d}
                                            </span>
                                        );
                                    })}
                                </div>
                            </>
                        ) : (
                            <div className="text-sm text-red-600 mt-1">Prakriti missing. Diet generation is disabled.</div>
                        )}
                    </div>
                    <p className="text-sm text-gray-600">
                        {PIPELINE_DESCRIPTION}
                    </p>
                    <button
                        onClick={handleGenerate}
                        disabled={loading || patientLoading || !patientInfo?.prakriti}
                        className="w-full flex items-center justify-center gap-2 py-2.5 px-4 border border-transparent rounded-lg shadow-sm text-sm font-medium text-white bg-green-600 hover:bg-green-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-green-500 disabled:opacity-50 transition"
                    >
                        {loading ? <RefreshCw className="animate-spin" size={20} /> : <UtensilsCrossed size={20} />}
                        {loading
                            ? (jobStatus === "running" ? "Running…" : "Queued…")
                            : "Generate Diet Plan"
                        }
                    </button>

                    {/* ─── Ayurvedic Analysis (sidebar) ─── */}
                    {generatedDiet && (
                        <div className="space-y-4 pt-4 border-t border-gray-100">
                            {/* Confidence */}
                            {generatedDiet.dietConfidence !== undefined && (
                                <ConfidenceMeter score={liveConfidence ?? generatedDiet.dietConfidence} level={generatedDiet.confidenceLevel || "n/a"} />
                            )}

                            {/* Score breakdown */}
                            {Object.keys(sb).length > 0 && (
                                <div className="space-y-2">
                                    <div className="text-xs font-semibold text-gray-600 uppercase tracking-wide flex items-center gap-1">
                                        <BarChart3 size={14} /> Plan checks
                                        <span title="Plan-level checks that make up Diet Confidence. This is not the seven-signal decomposition of a food's score." className="cursor-help text-gray-400"><Info size={11} /></span>
                                    </div>
                                    {[
                                        { key: "composite_avg", label: "Composite avg (raw, −1…+1)", color: "bg-blue-500", raw: true },
                                        { key: "viruddha_safety", label: "Viruddha pair safety", color: "bg-green-500", raw: false },
                                        { key: "calorie_adequacy", label: "Calorie adequacy", color: "bg-amber-500", raw: false },
                                        { key: "balance_score", label: "Meal balance", color: "bg-purple-500", raw: false },
                                        { key: "kg_avg", label: "KG signal mean (raw, −1…+1)", color: "bg-cyan-500", raw: true },
                                    ].map(({ key, label, color, raw }) =>
                                        sb[key] !== undefined ? (
                                            <div key={key}>
                                                <div className="flex justify-between text-xs text-gray-600 mb-0.5">
                                                    <span className="flex items-center gap-1">
                                                        {label}
                                                        <span title={PLAN_CHECK_DEFS[key]} aria-label={PLAN_CHECK_DEFS[key]} className="cursor-help text-gray-400"><Info size={11} /></span>
                                                    </span>
                                                    <span className="font-medium">
                                                        {key === "kg_avg" && ws.kg_unavailable ? "unavailable — signal skipped" : raw ? sb[key].toFixed(2) : `${(sb[key] * 100).toFixed(0)}%`}
                                                    </span>
                                                </div>
                                                <ScoreBar value={raw ? (sb[key] + 1) / 2 : sb[key]} color={color} />
                                            </div>
                                        ) : null
                                    )}
                                </div>
                            )}

                            {/* Warning summary */}
                            {Object.keys(ws).length > 0 && (ws.total > 0) && (
                                <div className="bg-amber-50 border border-amber-200 rounded-lg p-3">
                                    <div className="text-xs font-semibold text-amber-700 mb-1 flex items-center gap-1">
                                        <Shield size={14} /> Warning Summary
                                    </div>
                                    <div className="grid grid-cols-2 gap-1 text-xs text-amber-800">
                                        <span>Apathya items:</span><span className="font-semibold">{ws.apathya_items}</span>
                                        <span>Viruddha warnings:</span><span className="font-semibold">{severitySummary(ws.viruddha_by_severity)}</span>
                                        <span>Knowledge graph:</span>
                                        <span className="font-semibold">
                                            {ws.kg_unavailable ? "unavailable — signal skipped" : `${ws.kg_conflicts ?? 0} conflicts · ${ws.kg_info ?? 0} info`}
                                        </span>
                                    </div>
                                </div>
                            )}

                            {/* Nutritional Summary */}
                            {(liveNutrition !== null || ns.total_daily_calories != null) && (
                                <div className="space-y-3">
                                    <div className="text-xs font-semibold text-gray-600 uppercase tracking-wide flex items-center gap-1">
                                        <Zap size={14} /> Daily Nutrition
                                    </div>
                                    <div className="text-center">
                                        <div className="text-3xl font-bold text-gray-900">{Math.round(liveNutrition?.calories || ns.total_daily_calories || 0)}</div>
                                        <div className="text-xs text-gray-500">Total kcal</div>
                                        {hasUnsavedEdits() && (
                                            <div className="text-xs text-amber-700">Estimate. Save the draft to recalculate.</div>
                                        )}
                                        {ns.incomplete_items?.length > 0 && (
                                            <div className="text-xs text-amber-700">Incomplete: no nutrition data for {ns.incomplete_items.join(", ")}.</div>
                                        )}
                                        {ns.atwater_ok === false && (
                                            <div className="mt-1 text-[11px] text-red-700" title={ATWATER_NOTE}>
                                                Macros imply ≈{Math.round(ns.atwater_kcal)} kcal — see flagged items
                                            </div>
                                        )}
                                    </div>
                                    <div className="flex justify-around">
                                        <MacroRing label="Protein" value={liveNutrition?.protein ?? ns.total_macros?.protein ?? 0} unit="g" color="border-blue-400" />
                                        <MacroRing label="Carbs"   value={liveNutrition?.carbs   ?? ns.total_macros?.carbs   ?? 0} unit="g" color="border-amber-400" />
                                        <MacroRing label="Fats"    value={liveNutrition?.fats    ?? ns.total_macros?.fats    ?? 0} unit="g" color="border-pink-400" />
                                        <MacroRing label="Fiber"   value={liveNutrition?.fiber   ?? ns.total_macros?.fiber   ?? 0} unit="g" color="border-green-400" />
                                    </div>
                                </div>
                            )}

                            {/* Dietary Guidance */}
                            {generatedDiet.dietaryGuidance && Object.keys(generatedDiet.dietaryGuidance).length > 0 && (
                                <div className="space-y-3 pt-3 border-t border-gray-100">
                                    <div className="text-xs font-semibold text-gray-600 uppercase tracking-wide flex items-center gap-1">
                                        <Heart size={14} /> Dietary Guidance ({(generatedDiet.dominantDoshas as string[]).join("-") || generatedDiet.prakriti})
                                    </div>
                                    <div className="space-y-2">
                                        <div className="bg-green-50 border border-green-200 rounded-lg p-2.5">
                                            <div className="text-xs font-semibold text-green-700 mb-1">✅ Foods to Favor</div>
                                            <p className="text-xs text-green-800 leading-relaxed">{generatedDiet.dietaryGuidance.foods_to_favor}</p>
                                        </div>
                                        <div className="bg-red-50 border border-red-200 rounded-lg p-2.5">
                                            <div className="text-xs font-semibold text-red-700 mb-1">❌ Foods to Avoid</div>
                                            <p className="text-xs text-red-800 leading-relaxed">{generatedDiet.dietaryGuidance.foods_to_avoid}</p>
                                        </div>
                                        <div className="bg-blue-50 border border-blue-200 rounded-lg p-2.5">
                                            <div className="text-xs font-semibold text-blue-700 mb-1">🧘 Lifestyle</div>
                                            <p className="text-xs text-blue-800 leading-relaxed">{generatedDiet.dietaryGuidance.lifestyle}</p>
                                        </div>
                                    </div>
                                </div>
                            )}
                        </div>
                    )}
                </div>

                {/* ─── Diet Plan — independent scroll ─── */}
                <div className="flex-1 overflow-y-auto min-w-0 p-6 bg-gray-50 space-y-6">
                    {!generatedDiet ? (
                        <div className="bg-white p-12 rounded-xl shadow-sm border border-gray-200 text-center">
                            <UtensilsCrossed size={48} className="mx-auto text-gray-300 mb-4" />
                            <p className="text-gray-400 text-lg">No diet plan generated yet</p>
                            <p className="text-gray-300 text-sm mt-1">Select a patient and click Generate to create an Ayurvedic diet plan</p>
                        </div>
                    ) : (
                        <>
                            {/* ─── Excluded by clinical constraints ─── */}
                            {generatedDiet.excludedFoods?.length > 0 && (
                                <div className="bg-red-50 border border-red-200 rounded-xl p-5 space-y-2">
                                    <div className="flex items-center text-red-700 font-semibold text-sm">
                                        <Shield className="mr-2" size={18} /> Excluded by clinical constraints
                                    </div>
                                    <table className="w-full text-sm text-red-900">
                                        <tbody>
                                            {generatedDiet.excludedFoods.map((x: { food: string; reason: string }, i: number) => (
                                                <tr key={i} className="align-top">
                                                    <td className="pr-4 py-0.5 font-medium whitespace-nowrap">{x.food}</td>
                                                    <td className="py-0.5 text-xs">{x.reason}</td>
                                                </tr>
                                            ))}
                                        </tbody>
                                    </table>
                                </div>
                            )}

                            {/* ─── KG conflicts (warnings) ─── */}
                            {kg.conflicts.length > 0 && (
                                <div className="bg-orange-50 border border-orange-200 rounded-xl p-5 space-y-2">
                                    <div className="flex items-center text-orange-700 font-semibold text-sm">
                                        <AlertTriangle className="mr-2" size={18} /> Knowledge-graph conflicts (dosha aggravation)
                                    </div>
                                    <div className="space-y-2 text-sm text-orange-800">
                                        {kg.conflicts.map((w) => {
                                            const { body, source } = splitKgSource(w.message);
                                            const idx = w.idx;
                                            return (
                                                <div key={idx} className="flex items-start gap-2">
                                                    <span className="mt-0.5">{SEVERITY_ICON[w.severity] || "⚠️"}</span>
                                                    <div>
                                                        <div className="text-sm">{body}</div>
                                                        {source && <div className="text-[11px] text-orange-600">KG edge · source: {source}</div>}
                                                        <label className="text-xs text-orange-700 inline-flex items-center gap-2 mt-1">
                                                            <input type="checkbox" checked={Boolean(overriddenKgWarnings[idx])} onChange={(e) => setOverriddenKgWarnings((prev) => ({ ...prev, [idx]: e.target.checked }))} />
                                                            Doctor override
                                                        </label>
                                                        {overriddenKgWarnings[idx] && (
                                                            <RationaleField value={overrideReasons[`kg-${idx}`] || ""} onChange={(v) => setReason(`kg-${idx}`, v)} />
                                                        )}
                                                    </div>
                                                </div>
                                            );
                                        })}
                                    </div>
                                </div>
                            )}

                            {/* ─── KG information (not warnings) ─── */}
                            {(kg.info.length > 0 || kg.unavailable) && (
                                <div className="bg-white border border-gray-200 rounded-xl p-5 space-y-2">
                                    <div className="flex items-center text-gray-700 font-semibold text-sm">
                                        <Info className="mr-2" size={18} /> Knowledge-graph notes
                                    </div>
                                    {kg.unavailable && (
                                        <div className="text-sm text-gray-600">Knowledge graph unavailable — KG signal skipped for this plan.</div>
                                    )}
                                    <div className="space-y-1.5 text-sm text-gray-700">
                                        {kg.info.map((w) => {
                                            const { body, source } = splitKgSource(w.message);
                                            return (
                                                <div key={w.idx}>
                                                    <span>{body}</span>
                                                    {source && <span className="ml-2 text-[11px] text-gray-400">KG edge · source: {source}</span>}
                                                </div>
                                            );
                                        })}
                                    </div>
                                </div>
                            )}

                            {/* ─── Viruddha Warnings ─── */}
                            {generatedDiet.warnings.length > 0 && (
                                <div className="bg-yellow-50 border-l-4 border-yellow-400 rounded-r-xl p-5">
                                    <div className="flex items-center text-yellow-800 font-semibold text-sm mb-2">
                                        <Info className="mr-2" size={18} /> Incompatible Combinations (Viruddha)
                                    </div>
                                    <div className="text-sm text-yellow-700 space-y-1">
                                        {generatedDiet.warnings.map((w: string, idx: number) => (
                                            <div key={idx} className="flex items-start justify-between gap-2">
                                                <span>
                                                    • {w}
                                                    {viruddhaItems[idx]?.severity && (
                                                        <span className="ml-1 text-xs uppercase opacity-75">[{viruddhaItems[idx].severity}]</span>
                                                    )}
                                                </span>
                                                <div className="shrink-0 flex flex-col items-end gap-1">
                                                    <label className="text-xs text-yellow-700 inline-flex items-center gap-2">
                                                        <input type="checkbox" checked={Boolean(overriddenViruddhaWarnings[idx])} onChange={(e) => setOverriddenViruddhaWarnings((prev) => ({ ...prev, [idx]: e.target.checked }))} />
                                                        Override
                                                    </label>
                                                    {overriddenViruddhaWarnings[idx] && (
                                                        <RationaleField value={overrideReasons[`viruddha-${idx}`] || ""} onChange={(v) => setReason(`viruddha-${idx}`, v)} />
                                                    )}
                                                </div>
                                            </div>
                                        ))}
                                    </div>
                                </div>
                            )}

                            {/* ─── Structured Warnings ─── */}
                            {observations.length > 0 && (
                                <div className="space-y-2">
                                    <div className="flex items-center text-gray-700 font-semibold text-sm">
                                        <AlertTriangle className="mr-2" size={16} /> Clinical Observations
                                    </div>
                                    {observations.map((w: any, idx: number) => {
                                        const styles: Record<string, string> = {
                                            high: "bg-red-50 border-red-300 text-red-800",
                                            medium: "bg-amber-50 border-amber-300 text-amber-800",
                                            low: "bg-green-50 border-green-300 text-green-800",
                                        };
                                        const icons: Record<string, string> = { high: "🚫", medium: "⚠️", low: "ℹ️" };
                                        return (
                                            <div key={idx} className={`border rounded-lg p-3 text-sm ${styles[w.severity] || "bg-gray-50 border-gray-300 text-gray-800"}`}>
                                                <span className="mr-1">{icons[w.severity] || "ℹ️"}</span>
                                                <span className="font-medium capitalize">[{w.type}]</span> {w.message}
                                                {w.food && <span className="ml-1 text-xs opacity-75">({w.food})</span>}
                                            </div>
                                        );
                                    })}
                                </div>
                            )}

                            {/* ─── Meals ─── */}
                            {generatedDiet.meals.map((meal: any, mealIdx: number) => {
                                const MealIcon = MEAL_ICONS[meal.type] || Sun;
                                const mealCal = meal.effectiveCalories || meal.calories || 0;
                                const mealMacros = meal.effectiveMacros || meal.macros || {};
                                return (
                                    <div key={mealIdx} className="bg-white rounded-xl shadow-sm border border-gray-200 overflow-hidden">
                                        {/* Meal header */}
                                        <div className="bg-gradient-to-r from-green-50 to-emerald-50 border-b border-gray-200 px-5 py-4">
                                            <div className="flex items-center justify-between">
                                                <div className="flex items-center gap-3">
                                                    <div className="w-10 h-10 rounded-full bg-green-100 flex items-center justify-center">
                                                        <MealIcon size={20} className="text-green-700" />
                                                    </div>
                                                    <div>
                                                        <h3 className="font-semibold text-gray-900 text-lg">{meal.type}</h3>
                                                        <div className="flex items-center gap-3 text-xs text-gray-500 mt-0.5">
                                                            <span className="flex items-center gap-1"><Flame size={12} />{Math.round(mealCal)} kcal</span>
                                                            <AtwaterFlag ok={meal._atwaterOk} atwater={meal._atwaterKcal} />
                                                            {mealMacros.protein && <span>P: {mealMacros.protein.toFixed(1)}g</span>}
                                                            {mealMacros.carbs && <span>C: {mealMacros.carbs.toFixed(1)}g</span>}
                                                            {mealMacros.fats && <span>F: {mealMacros.fats.toFixed(1)}g</span>}
                                                        </div>
                                                    </div>
                                                </div>
                                                {/* Group composition chips */}
                                                <div className="flex gap-1.5 flex-wrap justify-end">
                                                    {Object.entries(meal.groupComposition || {}).map(([group, count]) => (
                                                        <span key={group} className={`px-2 py-0.5 rounded-full text-[10px] font-medium ${CATEGORY_GROUP_COLORS[group] || "bg-gray-100 text-gray-600"}`}>
                                                            {group} ×{count as number}
                                                        </span>
                                                    ))}
                                                </div>
                                            </div>
                                            {/* Why this meal */}
                                            {meal.whyThisMeal && (
                                                <div className="mt-3 bg-white/70 rounded-lg p-3 text-sm text-gray-700 border border-green-100">
                                                    <div className="text-xs font-semibold text-green-700 mb-1 flex items-center gap-1">
                                                        <Heart size={12} /> Ayurvedic Rationale
                                                    </div>
                                                    {meal.whyThisMeal.split("\n").map((line: string, i: number) => (
                                                        <div key={i} className={i === 0 ? "font-medium" : ""}>{line}</div>
                                                    ))}
                                                </div>
                                            )}
                                        </div>

                                        {/* Food items */}
                                        <div className="p-5 space-y-3">
                                            {meal.itemScores?.length > 0 ? (
                                                /* ─── Rich item cards (when score data available) ─── */
                                                meal.itemScores.map((score: any, i: number) => {
                                                    const effect = DOSHA_EFFECT_STYLES[score.dosha_rule_effect] || DOSHA_EFFECT_STYLES.Neutral;
                                                    const EffectIcon = effect.icon;
                                                    const scoreKey = `${mealIdx}-${i}`;
                                                    const isExpanded = expandedScores[scoreKey];
                                                    return (
                                                        <div key={i} className="border border-gray-100 rounded-lg hover:border-gray-200 transition">
                                                            {/* Item main row */}
                                                            <div className="p-3 flex items-start gap-3">
                                                                <div className="flex-1 min-w-0">
                                                                    <div className="flex items-center gap-2 flex-wrap">
                                                                        <input
                                                                            value={meal.items[i] || score.name}
                                                                            onChange={(e) => updateMealItem(mealIdx, i, e.target.value)}
                                                                            className="font-medium text-gray-900 border-b border-transparent hover:border-gray-300 focus:border-green-500 focus:outline-none px-0 py-0 bg-transparent text-sm"
                                                                        />
                                                                        {/* Category badge */}
                                                                        <span className={`px-1.5 py-0.5 rounded text-[10px] font-medium ${CATEGORY_GROUP_COLORS[score.category_group] || "bg-gray-100 text-gray-600"}`}>
                                                                            {score.category}
                                                                        </span>
                                                                        {/* Dosha effect badge */}
                                                                        {score.dosha_rule_effect && (
                                                                            <span className={`inline-flex items-center gap-1 px-1.5 py-0.5 rounded text-[10px] font-medium ${effect.bg} ${effect.text}`}>
                                                                                <EffectIcon size={10} />
                                                                                {score.dosha_rule_effect}
                                                                            </span>
                                                                        )}
                                                                        {/* Pathya badge */}
                                                                        {score.pathya_class && (
                                                                            <span className={`px-1.5 py-0.5 rounded text-[10px] font-medium ${score.pathya_class === "Pathya" ? "bg-green-50 text-green-700 border border-green-200" : "bg-red-50 text-red-700 border border-red-200"}`}>
                                                                                {score.pathya_class === "Pathya" ? "✓ Pathya" : "✗ Apathya"}
                                                                            </span>
                                                                        )}
                                                                    </div>
                                                                    {/* Explanation */}
                                                                    {score.explanation && (
                                                                        <p className="text-xs text-gray-500 mt-1 leading-relaxed">{score.explanation}</p>
                                                                    )}
                                                                    {/* Pathya reason */}
                                                                    {score.pathya_reason && (
                                                                        <p className="text-[11px] text-green-600 mt-0.5 italic">{score.pathya_reason}</p>
                                                                    )}
                                                                    {/* Quick stats row */}
                                                                    {score.effective_calories !== undefined && <div className="flex items-center gap-4 mt-2 text-xs text-gray-500">
                                                                        <span className="flex items-center gap-1"><Apple size={11} />{score.serving_grams}g</span>
                                                                        <span className="flex items-center gap-1"><Flame size={11} />{Math.round(score.effective_calories)} kcal</span>
                                                                        <AtwaterFlag ok={score.atwater_ok} atwater={score.atwater_kcal} />
                                                                        {score.effective_macros && (
                                                                            <>
                                                                                <span>P: {score.effective_macros.protein?.toFixed(1)}g</span>
                                                                                <span>C: {score.effective_macros.carbs?.toFixed(1)}g</span>
                                                                                <span>F: {score.effective_macros.fats?.toFixed(1)}g</span>
                                                                            </>
                                                                        )}
                                                                    </div>}
                                                                </div>

                                                                {/* Score + actions */}
                                                                <div className="flex flex-col items-end gap-1 shrink-0">
                                                                    {score.total_score !== undefined && <div className="text-right">
                                                                        <div className="text-lg font-bold text-gray-900">{score.total_score.toFixed(2)}</div>
                                                                        <div className="text-[10px] text-gray-400" title="Composite score plus template bonus and pairwise Viruddha penalty">total score</div>
                                                                    </div>}
                                                                    <div className="flex gap-1">
                                                                        {score.total_score !== undefined && <button
                                                                            type="button"
                                                                            onClick={() => toggleScoreExpand(scoreKey)}
                                                                            className="p-1 text-gray-400 hover:text-gray-600 rounded"
                                                                            title="Score details"
                                                                        >
                                                                            {isExpanded ? <ChevronUp size={14} /> : <ChevronDown size={14} />}
                                                                        </button>}
                                                                        <button
                                                                            type="button"
                                                                            onClick={() => removeMealItem(mealIdx, i)}
                                                                            className="p-1 text-gray-400 hover:text-red-500 rounded text-xs"
                                                                            title="Remove item"
                                                                        >
                                                                            ✕
                                                                        </button>
                                                                    </div>
                                                                </div>
                                                            </div>

                                                            {/* Expanded score details */}
                                                            {isExpanded && (
                                                                <div className="border-t border-gray-100 bg-gray-50/50 px-3 py-2.5 space-y-2">
                                                                    <div className="text-[11px] font-semibold text-gray-600 uppercase tracking-wide">Raw signal values</div>
                                                                    <div className="text-[10px] text-gray-400">Unweighted inputs. They do not sum to the score: the engine also applies a metadata factor and a Pathya boost that the response does not return.</div>
                                                                    <div className="grid grid-cols-2 gap-x-6 gap-y-1.5 text-xs">
                                                                                        <div className="flex justify-between">
                                                                            <span className="text-gray-500">Base composite</span>
                                                                            <span className="font-mono font-medium text-gray-800">{(score.base_composite_score ?? 0).toFixed(4)}</span>
                                                                        </div>
                                                                        <div className="flex justify-between">
                                                                            <span className="text-gray-500">Template bonus</span>
                                                                            <span className="font-mono font-medium text-gray-800">{(score.template_bonus ?? 0).toFixed(4)}</span>
                                                                        </div>
                                                                        <div className="flex justify-between">
                                                                            <span className="text-gray-500">KG score</span>
                                                                            <span className="font-mono font-medium text-gray-800">{(score.kg_score ?? 0).toFixed(4)}</span>
                                                                        </div>
                                                                        <div className="flex justify-between">
                                                                            <span className="text-gray-500">KG component</span>
                                                                            <span className="font-mono font-medium text-gray-800">{(score.kg_component ?? 0).toFixed(4)}</span>
                                                                        </div>
                                                                        <div className="flex justify-between">
                                                                            <span className="text-gray-500">Dosha rule</span>
                                                                            <span className="font-mono font-medium text-gray-800">{score.dosha_rule_effect} ({(score.dosha_rule_score ?? 0).toFixed(2)})</span>
                                                                        </div>
                                                                        <div className="flex justify-between">
                                                                            <span className="text-gray-500">Dosha component</span>
                                                                            <span className="font-mono font-medium text-gray-800">{(score.dosha_rule_component ?? 0).toFixed(4)}</span>
                                                                        </div>
                                                                        <div className="flex justify-between">
                                                                            <span className="text-gray-500">Taste-dosha (rasa)</span>
                                                                            <span className={`font-mono font-medium ${(score.taste_dosha_score ?? 0) > 0 ? "text-green-600" : (score.taste_dosha_score ?? 0) < 0 ? "text-red-600" : ""}`}>
                                                                                {(score.taste_dosha_score ?? 0).toFixed(4)}
                                                                            </span>
                                                                        </div>
                                                                        <div className="flex justify-between">
                                                                            <span className="text-gray-500">Nutrient alignment</span>
                                                                            <span className={`font-mono font-medium ${(score.nutrient_alignment_score ?? 0) < 0 ? "text-red-600" : "text-green-600"}`}>
                                                                                {(score.nutrient_alignment_score ?? 0).toFixed(4)}
                                                                            </span>
                                                                        </div>
                                                                        <div className="flex justify-between">
                                                                            <span className="text-gray-500">Aggravation penalty</span>
                                                                            <span className={`font-mono font-medium ${(score.aggravation_penalty ?? 0) < 0 ? "text-red-600" : ""}`}>
                                                                                {(score.aggravation_penalty ?? 0).toFixed(4)}
                                                                            </span>
                                                                        </div>
                                                                        <div className="flex justify-between">
                                                                            <span className="text-gray-500">Viruddha risk</span>
                                                                            <span className={`font-mono font-medium ${(score.viruddha_risk_penalty ?? 0) < 0 ? "text-red-600" : ""}`}>
                                                                                {(score.viruddha_risk_penalty ?? 0).toFixed(4)}
                                                                            </span>
                                                                        </div>
                                                                        <div className="flex justify-between">
                                                                            <span className="text-gray-500">Pairwise viruddha</span>
                                                                            <span className={`font-mono font-medium ${(score.pairwise_viruddha_penalty ?? 0) < 0 ? "text-red-600" : ""}`}>
                                                                                {(score.pairwise_viruddha_penalty ?? 0).toFixed(4)}
                                                                            </span>
                                                                        </div>
                                                                    </div>
                                                                    {score.viruddha_flags?.length > 0 && (
                                                                        <div className="text-xs text-red-600 mt-1">
                                                                            Viruddha flags: {score.viruddha_flags.join(", ")}
                                                                        </div>
                                                                    )}
                                                                    {Object.keys(score.dosha_effect || {}).length > 0 && (
                                                                        <div className="text-xs text-gray-600 mt-1">
                                                                            Dosha effects: {Object.entries(score.dosha_effect).map(([k, v]) => `${k}: ${(v as string[]).join(", ")}`).join("; ")}
                                                                        </div>
                                                                    )}
                                                                    {/* Visual score bar */}
                                                                    <div className="mt-2">
                                                                        <ScoreBar value={score.total_score ?? 0} max={0.5} color={
                                                                            (score.total_score ?? 0) > 0.2 ? "bg-green-500" :
                                                                            (score.total_score ?? 0) > 0.1 ? "bg-amber-500" : "bg-red-400"
                                                                        } />
                                                                    </div>
                                                                </div>
                                                            )}
                                                        </div>
                                                    );
                                                })
                                            ) : (
                                                /* Fallback: plain item inputs */
                                                meal.items.map((item: string, i: number) => (
                                                    <div key={i} className="flex gap-2">
                                                        <input
                                                            value={item}
                                                            onChange={(e) => updateMealItem(mealIdx, i, e.target.value)}
                                                            className="flex-1 border border-gray-300 rounded-md px-2 py-1 text-sm"
                                                        />
                                                        <button type="button" onClick={() => removeMealItem(mealIdx, i)} className="px-2 py-1 text-xs border border-gray-300 rounded-md hover:bg-gray-50">
                                                            Remove
                                                        </button>
                                                    </div>
                                                ))
                                            )}

                                            {/* Manually added items (beyond itemScores range) */}
                                            {meal.itemScores?.length > 0 &&
                                                meal.items.slice(meal.itemScores.length).map((item: string, relIdx: number) => {
                                                    const absIdx = meal.itemScores.length + relIdx;
                                                    const extra = meal.extraItems?.[relIdx];
                                                    return (
                                                        <div key={`extra-${absIdx}`} className="border border-dashed border-green-200 rounded-lg p-3 flex items-center gap-3 bg-green-50/40">
                                                            <div className="flex-1 min-w-0">
                                                                <input
                                                                    value={item}
                                                                    onChange={(e) => updateMealItem(mealIdx, absIdx, e.target.value)}
                                                                    className="font-medium text-gray-800 text-sm bg-transparent border-b border-transparent hover:border-gray-300 focus:border-green-500 focus:outline-none w-full"
                                                                />
                                                                {extra && (
                                                                    <div className="flex gap-3 text-xs text-gray-500 mt-1">
                                                                        <span className="flex items-center gap-1"><Flame size={11} />{Math.round(extra.calories)} kcal/100g</span>
                                                                        <span>P: {extra.protein.toFixed(1)}g</span>
                                                                        <span>C: {extra.carbs.toFixed(1)}g</span>
                                                                        <span>F: {extra.fats.toFixed(1)}g</span>
                                                                    </div>
                                                                )}
                                                            </div>
                                                            <span className="text-[10px] font-medium text-green-700 bg-green-100 px-1.5 py-0.5 rounded">Added</span>
                                                            <button type="button" onClick={() => removeMealItem(mealIdx, absIdx)} className="p-1 text-gray-400 hover:text-red-500 rounded" title="Remove">
                                                                <X size={14} />
                                                            </button>
                                                        </div>
                                                    );
                                                })
                                            }

                                            {/* Updated meal totals */}
                                            {(() => {
                                                const baseCal = meal.effectiveCalories || meal.calories || 0;
                                                const extraCal = (meal.extraItems || []).reduce((s: number, e: any) => s + (e.calories || 0), 0);
                                                const removedCal = (meal.itemScores?.length != null && meal._originalItemScores?.length != null)
                                                    ? 0 : 0;
                                                const total = baseCal + extraCal;
                                                if (!(meal.extraItems?.length > 0)) return null;
                                                return (
                                                    <div className="text-xs text-gray-500 bg-gray-50 rounded px-3 py-1.5 flex gap-4">
                                                        <span className="font-semibold text-gray-700">Updated meal total:</span>
                                                        <span className="flex items-center gap-1"><Flame size={11} />{Math.round(total)} kcal</span>
                                                    </div>
                                                );
                                            })()}

                                            {/* Food search + Add item */}
                                            <div className="pt-2 border-t border-gray-100">
                                                <div className="relative">
                                                    <div className="flex gap-2">
                                                        <div className="relative flex-1">
                                                            <Search size={14} className="absolute left-3 top-1/2 -translate-y-1/2 text-gray-400 pointer-events-none" />
                                                            <input
                                                                ref={(el) => { inputRefs.current[mealIdx] = el; }}
                                                                value={foodSearchQuery[mealIdx] ?? ""}
                                                                onChange={(e) => {
                                                                    setFoodSearchQuery((prev) => ({ ...prev, [mealIdx]: e.target.value }));
                                                                    openDropdown(mealIdx);
                                                                }}
                                                                onFocus={() => openDropdown(mealIdx)}
                                                                placeholder={foodsLoading ? "Loading foods…" : "Search food to add…"}
                                                                className="w-full pl-8 pr-3 py-1.5 border border-gray-200 rounded-lg text-sm bg-gray-50 focus:bg-white focus:border-green-300 focus:outline-none transition"
                                                                disabled={foodsLoading || foods.length === 0}
                                                            />
                                                        </div>
                                                        <button
                                                            type="button"
                                                            onClick={() => addMealItem(mealIdx)}
                                                            className="px-3 py-1.5 text-xs font-medium border border-green-200 text-green-700 bg-green-50 rounded-lg hover:bg-green-100 transition flex items-center gap-1"
                                                            disabled={foodsLoading || !foodSearchQuery[mealIdx]?.trim()}
                                                        >
                                                            <Plus size={13} /> Add
                                                        </button>
                                                    </div>

                                                    {/* Dropdown — rendered as a portal to escape overflow:hidden parents */}
                                                    {mounted && showFoodDropdown[mealIdx] && foods.length > 0 && dropdownPos[mealIdx] && createPortal(
                                                        <div
                                                            ref={portalRef}
                                                            style={{
                                                                position: "fixed",
                                                                top: dropdownPos[mealIdx].top,
                                                                left: dropdownPos[mealIdx].left,
                                                                width: dropdownPos[mealIdx].width,
                                                                zIndex: 9999,
                                                            }}
                                                            className="bg-white border border-gray-200 rounded-lg shadow-lg overflow-hidden max-h-56 overflow-y-auto"
                                                        >
                                                            {getFoodSearchResults(mealIdx).length === 0 ? (
                                                                <div className="px-3 py-2 text-xs text-gray-400">No matches</div>
                                                            ) : (
                                                                getFoodSearchResults(mealIdx).map((food) => {
                                                                    const doshaEntries = Object.entries(food.dosha_effect || {}).slice(0, 2);
                                                                    return (
                                                                        <button
                                                                            key={food.id}
                                                                            type="button"
                                                                            className="w-full text-left px-3 py-2 hover:bg-green-50 flex items-start gap-3 border-b border-gray-50 last:border-0"
                                                                            onMouseDown={(e) => {
                                                                                e.preventDefault();
                                                                                addMealItem(mealIdx, food.name);
                                                                            }}
                                                                        >
                                                                            <div className="flex-1 min-w-0">
                                                                                <div className="text-sm font-medium text-gray-800 truncate">{food.name}</div>
                                                                                <div className="flex gap-2 text-xs text-gray-500 mt-0.5">
                                                                                    {food.calories != null && (
                                                                                        <span className="flex items-center gap-0.5"><Flame size={10} />{food.calories} kcal/100g</span>
                                                                                    )}
                                                                                    {food.category && <span className="text-gray-400">{food.category}</span>}
                                                                                </div>
                                                                            </div>
                                                                            <div className="flex gap-1 flex-wrap justify-end shrink-0">
                                                                                {doshaEntries.map(([dosha, effect]) => (
                                                                                    <span key={dosha} className={`text-[10px] px-1.5 py-0.5 rounded font-medium ${
                                                                                        String(effect).toLowerCase().includes("decrease") || String(effect).toLowerCase().includes("pacif")
                                                                                            ? "bg-green-100 text-green-700"
                                                                                            : String(effect).toLowerCase().includes("increase") || String(effect).toLowerCase().includes("aggrav")
                                                                                            ? "bg-red-100 text-red-700"
                                                                                            : "bg-gray-100 text-gray-600"
                                                                                    }`}>
                                                                                        {dosha}: {String(effect)}
                                                                                    </span>
                                                                                ))}
                                                                            </div>
                                                                        </button>
                                                                    );
                                                                })
                                                            )}
                                                        </div>,
                                                        document.body
                                                    )}
                                                </div>
                                                {foodsError && <div className="text-xs text-red-600 mt-1">{foodsError}</div>}
                                            </div>
                                        </div>
                                    </div>
                                );
                            })}

                            {/* ─── Herbs ─── */}
                            <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-5">
                                <h3 className="font-semibold text-gray-900 mb-3 flex items-center gap-2">
                                    <Leaf size={18} className="text-green-600" /> Recommended Herbs
                                </h3>
                                <div className="flex flex-wrap gap-2">
                                    {generatedDiet.herbs.map((herb: string, i: number) => (
                                        <span key={i} className="inline-flex items-center gap-1.5 px-3 py-1.5 bg-green-50 text-green-700 rounded-full text-sm font-medium border border-green-100">
                                            <Droplets size={14} />
                                            {herb}
                                        </span>
                                    ))}
                                </div>
                            </div>

                            {/* ─── Disclaimer (backend text; every recommendation carries one) ─── */}
                            {generatedDiet.disclaimer && (
                                <div className="rounded-xl border border-gray-200 bg-gray-50 p-4 text-xs text-gray-600">
                                    <span className="font-semibold text-gray-700">Disclaimer: </span>{generatedDiet.disclaimer}
                                </div>
                            )}

                            {/* ─── Actions & Confirmation ─── */}
                            <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-5 space-y-4">
                                <div>
                                    <label className="block text-sm font-medium text-gray-700 mb-1">Doctor Notes (clinical rationale)</label>
                                    <textarea
                                        value={doctorNotes}
                                        onChange={(e) => setDoctorNotes(e.target.value)}
                                        rows={3}
                                        className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm focus:border-green-500 focus:ring-1 focus:ring-green-500 transition"
                                        placeholder="Optional notes for medico-legal traceability"
                                    />
                                </div>

                                {generatedDiet.savedVersion && (
                                    <div className="text-xs text-green-700 bg-green-50 border border-green-200 rounded-lg p-3 flex items-center gap-2">
                                        <CheckCircle size={16} />
                                        Saved clinical version: {generatedDiet.savedVersion.version_number}
                                    </div>
                                )}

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
                                            {missingRationale && (
                                                <span className="self-center text-xs text-red-600">Every override needs a clinical rationale.</span>
                                            )}
                                            <button
                                                onClick={handleSaveDraft}
                                                disabled={missingRationale}
                                                className="px-4 py-2 border border-gray-300 text-gray-700 rounded-lg hover:bg-gray-50 disabled:opacity-50 disabled:cursor-not-allowed transition"
                                            >
                                                Save as Draft
                                            </button>
                                            <button
                                                onClick={handlePrescribe}
                                                disabled={!reviewed || !consent || missingRationale}
                                                className="flex items-center gap-2 px-4 py-2 bg-green-600 text-white rounded-lg hover:bg-green-700 disabled:opacity-50 disabled:cursor-not-allowed transition"
                                            >
                                                <Save size={20} />
                                                Prescribe Diet
                                            </button>
                                        </>
                                    )}
                                </div>
                            </div>
                        </>
                    )}
                </div>
            </div>
        </div>
    );
}
