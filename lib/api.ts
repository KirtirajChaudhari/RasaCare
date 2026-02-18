import { MOCK_PATIENTS, MOCK_DIETS } from "./mockData";

const DEFAULT_API_BASE_URL = "http://localhost:8000/api/v1";
const CONFIGURED_API_BASE_URL = (process.env.NEXT_PUBLIC_API_BASE_URL || DEFAULT_API_BASE_URL).replace(/\/$/, "");
const API_BEARER_TOKEN = process.env.NEXT_PUBLIC_API_BEARER_TOKEN || null;
export const hasStaticBackendToken = Boolean(API_BEARER_TOKEN);
let runtimeBearerToken: string | null = null;

const BACKEND_TOKEN_KEY = "rcBackendToken";

const getIsDemo = () => {
    if (typeof window !== "undefined") {
        // Check localStorage first, then env var
        const local = localStorage.getItem("isDemo");
        if (local !== null) return local === "true";
    }
    return process.env.NEXT_PUBLIC_IS_DEMO === "true";
};

const getApiBaseUrl = () => {
    let base = CONFIGURED_API_BASE_URL;

    if (typeof window !== "undefined") {
        const hostname = window.location.hostname;
        const isBrowserLocalhost = hostname === "localhost" || hostname === "127.0.0.1";
        const configuredIsLoopback = /https?:\/\/(localhost|127\.0\.0\.1)/.test(CONFIGURED_API_BASE_URL);

        if ((!CONFIGURED_API_BASE_URL || configuredIsLoopback) && !isBrowserLocalhost) {
            const protocol = window.location.protocol;
            const apiPort = process.env.NEXT_PUBLIC_API_PORT || "8000";
            const apiPath = (process.env.NEXT_PUBLIC_API_PATH || "/api/v1").replace(/\/$/, "");
            base = `${protocol}//${hostname}:${apiPort}${apiPath}`;
        }
    }

    return base;
};

const buildUrl = (path: string) => {
    const base = getApiBaseUrl();
    return `${base}${path.startsWith("/") ? path : `/${path}`}`;
};

const getResolvedBearerToken = () => runtimeBearerToken || API_BEARER_TOKEN;

export const setApiAuthToken = (token: string | null) => {
    runtimeBearerToken = token;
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

export interface PatientDietItem {
    diet_plan_id: string;
    created_at: string;
    status: string;
    meal_plan: any;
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

async function request<T>(path: string, options?: RequestInit): Promise<T> {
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
                    message = errorBody?.detail || errorBody?.message || message;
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
    updatePatient: async (id: string, payload: Partial<PatientProfilePayload> & { prakriti?: string; vikriti?: string }) => {
        return request(`/patients/${id}`, {
            method: "PUT",
            body: JSON.stringify(payload),
        });
    },
    getPatientDiet: async (id: string): Promise<PatientDietItem[]> => {
        return request(`/patients/${id}/diet`);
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
    generateDietPlan: async (patientId: string) => {
        if (getIsDemo()) {
            const { MOCK_DIETS } = require("./mockData");
            return Promise.resolve(MOCK_DIETS[0] || {});
        }
        return request(`/diet/generate/${patientId}`, {
            method: "POST",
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
    createDoctorProfile: async (payload: { name: string; gender?: string; contact_details?: string }) => {
        return request("/doctor/profile", {
            method: "POST",
            body: JSON.stringify(payload),
        });
    },
    updateDoctorProfile: async (payload: { name?: string; gender?: string; contact_details?: string }) => {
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
    getHerb: async (id: string): Promise<Herb> => {
        if (getIsDemo()) {
            throw new Error("Herb details unavailable in demo mode");
        }
        return request(`/herbs/${id}`);
    },
    setToken: (token: string | null) => {
        setApiAuthToken(token);
    }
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

        return response.json() as Promise<{ access_token: string }>;
    },
};
