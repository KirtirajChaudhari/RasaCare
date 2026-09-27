// Readable key fields for an audit-log row (AUDIT.md F4). The raw JSON stays available behind an expander.

const short = (v: unknown) => (typeof v === "string" && v.length > 12 ? `${v.slice(0, 8)}…` : String(v));

const FIELDS: [key: string, label: string, fmt?: (v: unknown) => string][] = [
    ["patient_code", "Patient"],
    ["patient_id", "Patient ID", short],
    ["diet_plan_id", "Plan", short],
    ["version_number", "Version"],
    ["kg_overrides", "KG overrides"],
    ["viruddha_overrides", "Viruddha overrides"],
];

export function auditSummary(details: Record<string, unknown> | null | undefined): { label: string; value: string }[] {
    if (!details) return [];
    const out = FIELDS.filter(([k]) => details[k] != null && details[k] !== "").map(([k, label, fmt]) => ({
        label,
        value: fmt ? fmt(details[k]) : String(details[k]),
    }));
    // Patient code is enough when both are present.
    const hasCode = out.some((f) => f.label === "Patient");
    const rationales = Array.isArray(details.overrides)
        ? (details.overrides as { rationale?: string }[]).map((o) => o.rationale).filter(Boolean)
        : [];
    return [
        ...out.filter((f) => !(hasCode && f.label === "Patient ID")),
        ...rationales.map((r) => ({ label: "Rationale", value: String(r) })),
    ];
}
