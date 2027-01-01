import { MOCK_PATIENTS, MOCK_DIETS } from "./mockData";

// Env may hold the bare origin or the origin plus /api/v1; normalise so /api/v1 appears exactly once.
export const API_ORIGIN = (process.env.NEXT_PUBLIC_API_BASE_URL || process.env.NEXT_PUBLIC_API_URL || "https://rasacare.onrender.com")
    .trim()
    .replace(/\/+$/, "")
    .replace(/\/api\/v1$/, "");
const API_BASE_URL = `${API_ORIGIN}/api/v1`;
const API_BEARER_TOKEN = process.env.NEXT_PUBLIC_API_BEARER_TOKEN || null;
export const hasStaticBackendToken = Boolean(API_BEARER_TOKEN);
let runtimeBearerToken: string | null = null;

const BACKEND_TOKEN_KEY = "rcBackendToken";

const getIsDemo = () => {
    if (typeof window !== "undefined") {
        const local = localStorage.getItem("isDemo");
        if (local !== null) return local === "true";
    }
    return process.env.NEXT_PUBLIC_IS_DEMO === "true";
};

const getApiBaseUrl = () => API_BASE_URL;

const buildUrl = (path: string) => {
    const base = getApiBaseUrl();
    return `${base}${path.startsWith("/") ? path : `/${path}`}`;
};

const getResolvedBearerToken = () => runtimeBearerToken || API_BEARER_TOKEN;

export const setApiAuthToken = (token: string | null) => {
    runtimeBearerToken = token;
};

export const persistBackendToken = (token: string | null) => {
    if (typeof window !== "undefined") {
        if (token) {
            window.localStorage.setItem(BACKEND_TOKEN_KEY, token);
        } else {
            window.localStorage.removeItem(BACKEND_TOKEN_KEY);
        }
        window.dispatchEvent(new CustomEvent("rc-backend-token-updated", { detail: { token } }));
    }
    setApiAuthToken(token);
};

const clearInvalidBackendToken = () => {
    runtimeBearerToken = null;
    if (typeof window !== "undefined") {
        window.localStorage.removeItem(BACKEND_TOKEN_KEY);
        window.dispatchEvent(new CustomEvent("rc-backend-token-invalid"));
    }
};

export interface PatientProfilePayload {
    name: string;
    phone: string;
    patient_code: string;
    age?: number;
    dob?: string;
    gender?: string;
}

export interface PatientSelfProfile {
    id: string;
    name: string;
    phone: string;
    patient_code: string;
    age?: number;
    dob?: string;
    gender?: string;
    doctor_id?: string | null;
    last_visit?: string;
}

export interface Condition {
    code: string;
    name_en: string;
    name_mr: string;
    ayurvedic_name: string;
    category: string;
    requires_lab: string | null;
    display_order: number;
}

export interface MedicalHistory {
    id: string;
    patient_id: string;
    condition_code: string;
    condition_name: string;
    severity: string | null;
    hba1c: number | null;
    egfr: number | null;
    bmi: number | null;
    bp_systolic: number | null;
    bp_diastolic: number | null;
    cholesterol_total: number | null;
    cholesterol_ldl: number | null;
    cholesterol_hdl: number | null;
    triglycerides: number | null;
    uric_acid: number | null;
    creatinine: number | null;
    tsh: number | null;
    lab_values?: Record<string, any> | null;
    diagnosed_on: string | null;
    is_active: boolean;
    notes: string | null;
    created_at?: string | null;
    updated_at?: string | null;
    current_medications?: string[];
}

export interface SurgicalHistory {
    id: string;
    patient_id: string;
    surgery_code: string;
    surgery_name: string;
    surgery_type: string | null;
    surgery_date: string | null;
    months_post_op: number | null;
    complications: any[] | null;
    current_status: string | null;
    is_active: boolean;
    notes: string | null;
    created_at?: string | null;
    updated_at?: string | null;
}

export interface PatientDietItem {
    diet_plan_id: string;
    created_at: string;
    status: string;
    meal_plan: any;
    disclaimer?: string;
    doctor_name?: string | null;
}

export interface Herb {
    id: string;
    name: string;
    link?: string | null;
    preview?: string | null;
    rasa: string[];
    guna: string[];
    virya?: string | null;
    vipaka?: string | null;
    pacify: string[];
    aggravate: string[];
    tridosha: boolean;
    prabhav: string[];
    created_at: string;
}

export interface Food {
    id: string;
    name: string;
    category?: string | null;
    calories?: number | null;
    protein?: number | null;
    carbs?: number | null;
    fats?: number | null;
    fiber?: number | null;
    glycemic_index?: number | null;
    rasa: string[];
    guna: string[];
    virya?: string | null;
    vipaka?: string | null;
    dosha_effect: Record<string, string>;
    contraindications: string[];
}

export interface Recipe {
    id: string;
    name: string;
    recipe_type?: string | null;
    dosha_indicated: string[];
    herbs_used: string[];
    ingredients: string[];
    method?: string | null;
    benefits?: string | null;
    prep_time?: string | null;
    serves?: string | null;
    source?: string | null;
    disease_context: string[];
    rasa?: string | null;
    virya?: string | null;
    vipaka?: string | null;
    region?: string | null;
    calories?: number | null;
    created_at: string;
}

export interface PrakritiQuestionnaireQuestion {
    key: string;
    title: string;
    options: Array<{ value: number; label: string }>;
}

export interface AuditLogEntry {
    id: string;
    user_id: string | null;
    action: string;
    timestamp: string;
    details: Record<string, any> | null;
}

export interface AdherencePayload {
    date: string;
    water_intake: number;
    bowel_movement: string;
    mood: string;
    sleep_quality: number;
    notes?: string;
}

export interface AdherenceLogEntry {
    id: string;
    patient_id: string;
    date: string;
    water_intake: number;
    bowel_movement: string;
    mood: string;
    sleep_quality: number;
    notes: string | null;
    created_at: string;
}

export interface DailyPlanMeal {
    id: number;
    text: string;
    time: string;
    type: string;
    tags: string[];
}

export interface DailyPlanResponse {
    meals: DailyPlanMeal[];
    plan_date: string;
}

export interface DoctorPrescriptionItem {
    diet_plan_id: string;
    patient_id: string;
    patient_name: string;
    created_at: string;
    status: string;
    meal_plan: any;
}

export interface PrakritiQuestionnairePredictionResponse {
    predicted_prakriti: string;
    confidence_score: number;
    probabilities: Record<string, number>;
    inference_mode: "ml" | "heuristic";
    dosha_scores: { Vata: number; Pitta: number; Kapha: number };
    dominant_doshas: Array<"Vata" | "Pitta" | "Kapha">;
    score_profile: string;
    mapped_features: Record<string, string | null>;
    rule_based_profile?: string;
    ensemble_warning?: string | null;
    secondary_prakriti?: string | null;
    combined_prakriti?: string | null;
    is_dual_constitution?: boolean;
    decision_source?: "rule_engine_dominant" | "ml_ambiguous_rules" | "ml_only";
    rule_dominance?: number;
    ml_raw_prediction?: string | null;
}

async function request<T = any>(path: string, options?: RequestInit): Promise<T> {
    const headers = new Headers(options?.headers ?? {});
    headers.set("Accept", "application/json");
    const method = (options?.method || "GET").toUpperCase();

    if (options?.body && !headers.has("Content-Type")) {
        headers.set("Content-Type", "application/json");
    }

    const token = getResolvedBearerToken();
    if (token && !headers.has("Authorization")) {
        headers.set("Authorization", `Bearer ${token}`);
    }

    const url = buildUrl(path);

    for (let attempt = 0; attempt < 2; attempt++) {
        try {
            const response = await fetch(url, {
                ...options,
                headers,
                credentials: options?.credentials ?? "include",
            });

            if (!response.ok) {
                let message = "Request failed";
                try {
                    const errorBody = await response.json();
                    message = extractErrorMessage(errorBody);
                } catch {
                    // ignore non-json bodies
                }

                if (
                    response.status === 403 &&
                    typeof message === "string" &&
                    message.toLowerCase().includes("could not validate credentials")
                ) {
                    clearInvalidBackendToken();
                }

                throw new Error(message);
            }

            if (response.status === 204) {
                return undefined as T;
            }

            return response.json();
        } catch (err) {
            if (err instanceof TypeError && method === "GET" && attempt === 0) {
                await new Promise((resolve) => setTimeout(resolve, 300));
                continue;
            }

            if (err instanceof TypeError) {
                throw new Error("Unable to reach backend server");
            }
            throw err;
        }
    }

    throw new Error("Unable to reach backend server");
}

const extractErrorMessage = (errorBody: any): string => {
    const detail = errorBody?.detail;
    if (typeof detail === "string") {
        return detail;
    }

    if (Array.isArray(detail)) {
        const parsed = detail
            .map((item) => {
                if (typeof item === "string") return item;
                const location = Array.isArray(item?.loc) ? item.loc.join(".") : "field";
                const message = item?.msg || "Invalid value";
                return `${location}: ${message}`;
            })
            .filter(Boolean);
        if (parsed.length > 0) {
            return parsed.join("; ");
        }
    }

    if (typeof errorBody?.message === "string") {
        return errorBody.message;
    }

    return "Request failed";
};

export const api = {
    getPatients: async () => {
        if (getIsDemo()) {
            return Promise.resolve(MOCK_PATIENTS);
        }
        return request("/patients");
    },
    getPatient: async (id: string) => {
        if (getIsDemo()) {
            return Promise.resolve(MOCK_PATIENTS.find((p) => p.id === id));
        }
        return request(`/patients/${id}`);
    },
    getMedicalHistories: async (patientId: string): Promise<MedicalHistory[]> => {
        return request(`/patients/${patientId}/medical-histories`);
    },
    addMedicalHistory: async (patientId: string, payload: Partial<MedicalHistory>): Promise<MedicalHistory> => {
        return request(`/patients/${patientId}/medical-histories`, {
            method: "POST",
            body: JSON.stringify(payload),
        });
    },
    updateMedicalHistory: async (patientId: string, historyId: string, payload: Partial<MedicalHistory>): Promise<MedicalHistory> => {
        return request(`/patients/${patientId}/medical-histories/${historyId}`, {
            method: "PUT",
            body: JSON.stringify(payload),
        });
    },
    deleteMedicalHistory: async (patientId: string, historyId: string): Promise<void> => {
        return request(`/patients/${patientId}/medical-histories/${historyId}`, {
            method: "DELETE",
        });
    },
    getSurgicalHistories: async (patientId: string): Promise<SurgicalHistory[]> => {
        return request(`/patients/${patientId}/surgical-histories`);
    },
    addSurgicalHistory: async (patientId: string, payload: Partial<SurgicalHistory>): Promise<SurgicalHistory> => {
        return request(`/patients/${patientId}/surgical-histories`, {
            method: "POST",
            body: JSON.stringify(payload),
        });
    },
    updateSurgicalHistory: async (patientId: string, historyId: string, payload: Partial<SurgicalHistory>): Promise<SurgicalHistory> => {
        return request(`/patients/${patientId}/surgical-histories/${historyId}`, {
            method: "PUT",
            body: JSON.stringify(payload),
        });
    },
    deleteSurgicalHistory: async (patientId: string, historyId: string): Promise<void> => {
        return request(`/patients/${patientId}/surgical-histories/${historyId}`, {
            method: "DELETE",
        });
    },
    updatePatient: async (id: string, payload: Partial<PatientProfilePayload> & { prakriti?: string; vikriti?: string }) => {
        return request(`/patients/${id}`, {
            method: "PUT",
            body: JSON.stringify(payload),
        });
    },
    patchPatient: async (id: string, payload: Record<string, unknown>) => {
        return request(`/patients/${id}`, {
            method: "PATCH",
            body: JSON.stringify(payload),
        });
    },
    getConditions: async (): Promise<{ conditions: Condition[]; total: number; source: string }> => {
        return request("/clinical/conditions");
    },
    getPatientDiet: async (id: string): Promise<PatientDietItem[]> => {
        return request(`/patients/${id}/diet`);
    },
    getDietPlanVersions: async (planId: string) => {
        return request(`/diet/versions/${planId}`);
    },
    compareDietPlanVersions: async (planId: string, versionA: string, versionB: string) => {
        const a = encodeURIComponent(versionA);
        const b = encodeURIComponent(versionB);
        return request(`/diet/compare/${planId}?version_a=${a}&version_b=${b}`);
    },
    getMyProfile: async (): Promise<PatientSelfProfile> => {
        if (getIsDemo()) {
            return Promise.resolve({
                id: "demo",
                name: "Demo Patient",
                phone: "+1000000000",
                patient_code: "RC-DEMO",
            });
        }
        return request("/patients/self");
    },
    linkPatientByCode: async (patientCode: string) => {
        if (getIsDemo()) {
            return Promise.resolve({ success: true, patientCode });
        }
        return request("/patients/link", {
            method: "POST",
            body: JSON.stringify({ patient_code: patientCode }),
        });
    },
    syncPatientProfile: async (payload: PatientProfilePayload) => {
        if (getIsDemo()) {
            return Promise.resolve({ ...payload, id: "demo" });
        }
        return request("/patients/self", {
            method: "POST",
            body: JSON.stringify(payload),
        });
    },
    generateDietPlan: async (patientId: string): Promise<{ job_id: string; status: string }> => {
        if (getIsDemo()) {
            return Promise.resolve({ job_id: "demo-job", status: "complete" });
        }
        return request(`/diet/generate/${patientId}`, { method: "POST" });
    },
    getDietJob: async (jobId: string): Promise<{
        job_id: string;
        status: string;
        result?: any;
        error?: string;
    }> => {
        if (getIsDemo()) {
            return Promise.resolve({ job_id: jobId, status: "complete", result: {} });
        }
        return request(`/diet/jobs/${jobId}`);
    },
    saveEditedDietPlan: async (payload: {
        patient_id: string;
        original_plan_id: string;
        source_version_id: string;
        meals: { breakfast: string[]; lunch: string[]; dinner: string[] };
        overrides: {
            kg: Array<{ index: number; overridden: boolean; reason?: string }>;
            viruddha: Array<{ index: number; overridden: boolean; reason?: string }>;
        };
        doctor_notes?: string;
    }) => {
        return request("/diet/save-edited", {
            method: "POST",
            body: JSON.stringify(payload),
        });
    },
    generateDietPDF: async (dietPlan: any) => {
        if (getIsDemo()) {
            return Promise.resolve({ url: "https://www.w3.org/WAI/ER/tests/xhtml/testfiles/resources/pdf/dummy.pdf" });
        }
        return request("/diet/utils/generate-pdf", {
            method: "POST",
            body: JSON.stringify(dietPlan),
        });
    },
    // Doctor Profile
    getDoctorProfile: async () => {
        if (getIsDemo()) {
            return Promise.resolve(null); // Demo mode logic can be added later
        }
        return request("/doctor/profile");
    },
    createDoctorProfile: async (payload: {
        name: string;
        gender?: string;
        contact_details?: string;
        ug_degree?: string;
        pg_degree?: string;
        pg_specialisation?: string;
        university?: string;
        state_of_registration?: string;
        registration_number?: string;
        clinic_name?: string;
        clinic_address?: string;
    }) => {
        return request("/doctor/profile", {
            method: "POST",
            body: JSON.stringify(payload),
        });
    },
    updateDoctorProfile: async (payload: {
        name?: string;
        gender?: string;
        contact_details?: string;
        ug_degree?: string;
        pg_degree?: string;
        pg_specialisation?: string;
        university?: string;
        state_of_registration?: string;
        registration_number?: string;
        clinic_name?: string;
        clinic_address?: string;
    }) => {
        return request("/doctor/profile", {
            method: "PUT",
            body: JSON.stringify(payload),
        });
    },
    predictPrakriti: async (payload: {
        age: number;
        gender: string;
        digestion: string;
        sleep_pattern: string;
        appetite: string;
        body_frame: string;
        energy_level: string;
        skin_type: string;
        temperature_preference: string;
        bowel_pattern: string;
        weight_tendency?: string;
        hair_type?: string;
        climate_preference?: string;
        sweating?: string;
        activity_level?: string;
        emotional_tendency?: string;
        memory_type?: string;
        speech_pattern?: string;
    }) => {
        return request<{ predicted_prakriti: string; confidence_score: number }>("/ml/prakriti-predict", {
            method: "POST",
            body: JSON.stringify(payload),
        });
    },
    getPrakritiQuestionnaire: async (): Promise<PrakritiQuestionnaireQuestion[]> => {
        return request("/ml/prakriti-questionnaire");
    },
    predictPrakritiQuestionnaire: async (payload: Record<string, number>): Promise<PrakritiQuestionnairePredictionResponse> => {
        return request("/ml/prakriti-predict-questionnaire", {
            method: "POST",
            body: JSON.stringify(payload),
        });
    },
    getHerbs: async (): Promise<Herb[]> => {
        if (getIsDemo()) {
            return Promise.resolve([]);
        }
        return request("/herbs");
    },
    searchHerbs: async (query: string): Promise<Herb[]> => {
        if (getIsDemo()) {
            return Promise.resolve([]);
        }
        const q = encodeURIComponent(query);
        return request(`/herbs/search?q=${q}`);
    },
    getLiveCounts: async (): Promise<{ herbs: number; recipes: number }> => {
        // Render free tier cold-starts for ~30s; retry with backoff instead of giving up after one try.
        let lastError: unknown;
        for (let attempt = 0; attempt < 4; attempt++) {
            try {
                return await request("/stats/counts");
            } catch (err) {
                lastError = err;
                await new Promise((resolve) => setTimeout(resolve, 2000 * (attempt + 1)));
            }
        }
        throw lastError;
    },
    getHerb: async (id: string): Promise<Herb> => {
        if (getIsDemo()) {
            throw new Error("Herb details unavailable in demo mode");
        }
        return request(`/herbs/${id}`);
    },
    getRecipes: async (filters?: {
        recipe_type?: string;
        dosha?: string;
        source?: string;
        limit?: number;
    }): Promise<Recipe[]> => {
        if (getIsDemo()) return Promise.resolve([]);
        const params = new URLSearchParams();
        if (filters?.recipe_type) params.set("recipe_type", filters.recipe_type);
        if (filters?.dosha) params.set("dosha", filters.dosha);
        if (filters?.source) params.set("source", filters.source);
        if (filters?.limit != null) params.set("limit", String(filters.limit));
        const qs = params.toString();
        return request(`/recipes${qs ? `?${qs}` : ""}`);
    },
    searchRecipes: async (query: string): Promise<Recipe[]> => {
        if (getIsDemo()) return Promise.resolve([]);
        const q = encodeURIComponent(query);
        return request(`/recipes/search?q=${q}`);
    },
    getRecipeTypes: async (): Promise<string[]> => {
        if (getIsDemo()) return Promise.resolve([]);
        return request("/recipes/types");
    },
    getRecipe: async (id: string): Promise<Recipe> => {
        if (getIsDemo()) throw new Error("Recipe details unavailable in demo mode");
        return request(`/recipes/${id}`);
    },
    getFoods: async (opts?: { q?: string; limit?: number; skip?: number }): Promise<Food[]> => {
        if (getIsDemo()) return Promise.resolve([]);
        const params = new URLSearchParams();
        if (opts?.q) params.set("q", opts.q);
        if (opts?.limit != null) params.set("limit", String(opts.limit));
        if (opts?.skip != null) params.set("skip", String(opts.skip));
        const qs = params.toString();
        return request(`/foods${qs ? `?${qs}` : ""}`);
    },
    setToken: (token: string | null) => {
        setApiAuthToken(token);
    },
    // Audit Logs
    getAuditLogs: async (opts?: { action?: string; limit?: number; offset?: number }): Promise<AuditLogEntry[]> => {
        if (getIsDemo()) return Promise.resolve([]);
        const params = new URLSearchParams();
        if (opts?.action) params.set("action", opts.action);
        if (opts?.limit != null) params.set("limit", String(opts.limit));
        if (opts?.offset != null) params.set("offset", String(opts.offset));
        const qs = params.toString();
        return request(`/audit/logs${qs ? `?${qs}` : ""}`);
    },
    // Adherence Logs
    createAdherenceLog: async (payload: AdherencePayload): Promise<AdherenceLogEntry> => {
        return request("/adherence", {
            method: "POST",
            body: JSON.stringify(payload),
        });
    },
    getAdherenceLogs: async (opts?: { limit?: number; offset?: number }): Promise<AdherenceLogEntry[]> => {
        if (getIsDemo()) return Promise.resolve([]);
        const params = new URLSearchParams();
        if (opts?.limit != null) params.set("limit", String(opts.limit));
        if (opts?.offset != null) params.set("offset", String(opts.offset));
        const qs = params.toString();
        return request(`/adherence${qs ? `?${qs}` : ""}`);
    },
    // Daily Plan — returns latest diet plan formatted as checklist
    getDailyPlan: async (): Promise<DailyPlanResponse> => {
        if (getIsDemo()) return Promise.resolve({ meals: [], plan_date: new Date().toISOString() });
        return request("/adherence/daily-plan");
    },
    // Doctor: get all diet plans across patients
    getDoctorPrescriptions: async (): Promise<DoctorPrescriptionItem[]> => {
        if (getIsDemo()) return Promise.resolve([]);
        return request("/diet/prescriptions");
    },
};

export const backendAuth = {
    async ensureUser(payload: { email: string; password: string; role: "doctor" | "patient" | "admin" }) {
        const response = await fetch(buildUrl("/users"), {
            method: "POST",
            headers: {
                "Content-Type": "application/json",
                Accept: "application/json",
            },
            body: JSON.stringify(payload),
        });

        if (response.ok) {
            return response.json();
        }

        if (response.status === 400) {
            // User probably already exists; treat as success to keep the flow idempotent.
            return Promise.resolve(null);
        }

        let message = "Failed to sync backend user";
        try {
            const body = await response.json();
            message = body?.detail || body?.message || message;
        } catch {
            // ignore
        }
        throw new Error(message);
    },
    async login(email: string, password: string, scope?: string) {
        const form = new URLSearchParams();
        form.append("username", email);
        form.append("password", password);
        if (scope) {
            form.append("scope", scope);
        }

        const response = await fetch(buildUrl("/auth/login/access-token"), {
            method: "POST",
            headers: {
                "Content-Type": "application/x-www-form-urlencoded",
                Accept: "application/json",
            },
            body: form.toString(),
        });

        if (!response.ok) {
            let message = "Unable to obtain backend token";
            try {
                const body = await response.json();
                message = body?.detail || body?.message || message;
            } catch {
                // ignore
            }
            throw new Error(message);
        }

        return response.json() as Promise<{ access_token: string; role?: string; patient_code?: string | null; profile_needs_update?: boolean }>;
    },
    /** Sign-in methods registered for this email (e.g. ["google"]); [] if unknown or lookup fails. */
    async checkProvider(email: string): Promise<string[]> {
        try {
            const response = await fetch(buildUrl("/auth/check-provider"), {
                method: "POST",
                headers: { "Content-Type": "application/json", Accept: "application/json" },
                body: JSON.stringify({ email }),
            });
            if (!response.ok) return [];
            const body = await response.json();
            return Array.isArray(body?.providers) ? body.providers : [];
        } catch {
            return [];
        }
    },
    async loginWithSupabase(accessToken: string, role?: string) {
        const response = await fetch(buildUrl("/auth/login/supabase"), {
            method: "POST",
            headers: {
                "Content-Type": "application/json",
                Accept: "application/json",
            },
            body: JSON.stringify({ access_token: accessToken, role: role ?? null }),
        });

        if (!response.ok) {
            let message = "Unable to obtain backend token via Google login";
            try {
                const body = await response.json();
                message = body?.detail || body?.message || message;
            } catch {
                // ignore
            }
            throw new Error(message);
        }

        return response.json() as Promise<{ access_token: string; role?: string; patient_code?: string | null; profile_needs_update?: boolean }>;
    },
};
