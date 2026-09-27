// Mirrors backend presenter.VIRUDDHA_WARNING_TYPES: the list the UI renders and the
// warning_summary counters are both filtered by these types.
export const VIRUDDHA_WARNING_TYPES = ["viruddha_pair", "virya_conflict", "honey_heat"];

const SEVERITY_ORDER = ["critical", "high", "medium", "low"];

export const SEVERITY_ICON: Record<string, string> = { critical: "🚫", high: "🚫", medium: "⚠️", low: "ℹ️" };

/** "1 high · 1 medium", or "0" when there are none. */
export function severitySummary(counts: Record<string, number> | undefined): string {
    const parts = SEVERITY_ORDER.filter((s) => counts?.[s]).map((s) => `${counts![s]} ${s}`);
    return parts.length ? parts.join(" · ") : "0";
}

export type PlanWarning = { type: string; severity: string; message: string; food?: string | null };

// Mirrors backend presenter.KG_WARNING_TYPES.
export const KG_WARNING_TYPES = ["kg_conflict", "kg_info", "kg_unavailable"];

/**
 * Split KG items by what they are. Only conflicts are warnings (and overrideable); "pacifies"/"reduces"
 * items are information. Each keeps its index in the original kg_warnings list, which the save payload
 * uses to address overrides.
 */
export function routeKgWarnings(items: PlanWarning[]) {
    const withIdx = items.map((w, idx) => ({ ...w, idx }));
    return {
        conflicts: withIdx.filter((w) => w.type === "kg_conflict"),
        info: withIdx.filter((w) => w.type === "kg_info"),
        unavailable: withIdx.some((w) => w.type === "kg_unavailable"),
    };
}

/** Structured warnings not already rendered in the Viruddha or KG panels. */
export function otherObservations(items: PlanWarning[]): PlanWarning[] {
    return items.filter((w) => !VIRUDDHA_WARNING_TYPES.includes(w.type) && !KG_WARNING_TYPES.includes(w.type));
}

/**
 * "'Jeera Rice' pacifies Kapha (source: dosha_food_rules_v2)" → body + provenance. The text is read from
 * Neo4j at runtime; "source" is the edge property recording which file the edge was loaded from.
 */
export function splitKgSource(message: string): { body: string; source: string | null } {
    const m = message.match(/^(.*?)\s*\(source:\s*([^)]+)\)\s*$/);
    return m ? { body: m[1], source: m[2].trim() } : { body: message, source: null };
}

/** True when any ticked override has no non-blank rationale. The backend rejects such a save. */
export function missingOverrideRationale(
    kg: Record<number, boolean>,
    viruddha: Record<number, boolean>,
    reasons: Record<string, string>,
): boolean {
    const missing = (kind: string, ticked: Record<number, boolean>) =>
        Object.entries(ticked).some(([idx, on]) => on && !(reasons[`${kind}-${idx}`] || "").trim());
    return missing("kg", kg) || missing("viruddha", viruddha);
}
