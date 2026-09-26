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
