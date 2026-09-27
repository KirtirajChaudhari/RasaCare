// One date format for the whole app, always in India Standard Time (AUDIT.md F3).
// Backend DateTime columns are naive UTC ("2026-05-27T16:55:39.843729"); JS would read a zone-less
// string as *local* time, so it is treated as UTC here. Date-only strings ("2026-05-27") are calendar dates.

const TZ = "Asia/Kolkata";

function toDate(value: string | number | Date | null | undefined): Date | null {
    if (value == null || value === "") return null;
    if (value instanceof Date || typeof value === "number") return new Date(value);
    const s = value.trim();
    if (/^\d{4}-\d{2}-\d{2}$/.test(s)) return new Date(`${s}T00:00:00Z`);
    const hasZone = /(Z|[+-]\d{2}:?\d{2})$/.test(s);
    const d = new Date(hasZone ? s : `${s}Z`);
    return Number.isNaN(d.getTime()) ? null : d;
}

/** "27 May 2026" */
export function formatDate(value: string | number | Date | null | undefined, empty = "—"): string {
    const d = toDate(value);
    if (!d) return empty;
    const dateOnly = typeof value === "string" && /^\d{4}-\d{2}-\d{2}$/.test(value.trim());
    return d.toLocaleDateString("en-IN", { day: "numeric", month: "short", year: "numeric", timeZone: dateOnly ? "UTC" : TZ });
}

/** "27 May 2026, 10:25 pm" */
export function formatDateTime(value: string | number | Date | null | undefined, empty = "—"): string {
    const d = toDate(value);
    if (!d) return empty;
    return d.toLocaleString("en-IN", {
        day: "numeric", month: "short", year: "numeric", hour: "numeric", minute: "2-digit", timeZone: TZ,
    });
}
