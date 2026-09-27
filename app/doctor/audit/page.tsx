"use client";

import { useEffect, useState } from "react";
import { api, AuditLogEntry } from "@/lib/api";
import { formatDateTime } from "@/lib/formatDate";
import { auditSummary } from "@/lib/auditDetails";
import { Shield, Filter, RefreshCw } from "lucide-react";

const ACTION_LABELS: Record<string, string> = {
    diet_plan_generated: "Diet Plan Generated",
    diet_plan_edited: "Diet Plan Edited",
    patient_linked: "Patient Linked",
    adherence_logged: "Adherence Logged",
};

export default function AuditLogsPage() {
    const [logs, setLogs] = useState<AuditLogEntry[]>([]);
    const [loading, setLoading] = useState(true);
    const [actionFilter, setActionFilter] = useState("");

    const load = async () => {
        setLoading(true);
        try {
            const data = await api.getAuditLogs({
                action: actionFilter || undefined,
                limit: 100,
            });
            setLogs(data);
        } catch {
            setLogs([]);
        } finally {
            setLoading(false);
        }
    };

    useEffect(() => {
        load();
    }, [actionFilter]);

    const actionOptions = Object.keys(ACTION_LABELS);

    return (
        <div className="space-y-6">
            <div className="flex flex-wrap items-center justify-between gap-3">
                <div className="flex items-center gap-3">
                    <Shield className="text-green-600" size={28} />
                    <h1 className="text-2xl font-bold text-gray-900">Audit Logs</h1>
                </div>
                <button
                    onClick={load}
                    className="flex items-center gap-2 px-3 py-2 border border-gray-300 rounded-lg text-sm text-gray-600 hover:bg-gray-50"
                >
                    <RefreshCw size={16} />
                    Refresh
                </button>
            </div>

            {/* Filters */}
            <div className="flex items-center gap-3">
                <Filter size={16} className="text-gray-400" />
                <select
                    className="border border-gray-300 rounded-lg px-3 py-2 text-sm focus:ring-green-500 focus:border-green-500"
                    value={actionFilter}
                    onChange={(e) => setActionFilter(e.target.value)}
                >
                    <option value="">All Actions</option>
                    {actionOptions.map((a) => (
                        <option key={a} value={a}>
                            {ACTION_LABELS[a] || a}
                        </option>
                    ))}
                </select>
            </div>

            <div className="bg-white rounded-xl shadow-sm border border-gray-200 overflow-hidden">
                {loading ? (
                    <div className="p-8 text-center text-gray-500">Loading audit logs...</div>
                ) : logs.length === 0 ? (
                    <div className="p-8 text-center text-gray-500">No audit logs found.</div>
                ) : (
                    <div className="overflow-x-auto">
                        <table className="w-full text-left">
                            <thead className="bg-gray-50 text-gray-600 text-sm font-medium">
                                <tr>
                                    <th className="px-6 py-3">Timestamp</th>
                                    <th className="px-6 py-3">Action</th>
                                    <th className="px-6 py-3">User ID</th>
                                    <th className="px-6 py-3">Details</th>
                                </tr>
                            </thead>
                            <tbody className="divide-y divide-gray-100">
                                {logs.map((log) => (
                                    <tr key={log.id} className="hover:bg-gray-50 transition">
                                        <td className="px-6 py-4 text-sm text-gray-900 whitespace-nowrap">
                                            {formatDateTime(log.timestamp)}
                                        </td>
                                        <td className="px-6 py-4 text-sm">
                                            <span className="px-2 py-1 bg-blue-50 text-blue-700 rounded-full text-xs font-medium">
                                                {ACTION_LABELS[log.action] || log.action}
                                            </span>
                                        </td>
                                        <td className="px-6 py-4 text-sm text-gray-500 font-mono">
                                            {log.user_id ? log.user_id.substring(0, 8) + "..." : "—"}
                                        </td>
                                        <td className="px-6 py-4 text-sm text-gray-600 max-w-md">
                                            {auditSummary(log.details).length > 0 ? (
                                                <div className="flex flex-wrap gap-x-3 gap-y-1">
                                                    {auditSummary(log.details).map(({ label, value }, i) => (
                                                        <span key={i}><span className="text-gray-400">{label}:</span> {value}</span>
                                                    ))}
                                                </div>
                                            ) : (
                                                <span className="text-gray-400">—</span>
                                            )}
                                            {log.details && Object.keys(log.details).length > 0 && (
                                                <details className="mt-1">
                                                    <summary className="cursor-pointer text-xs text-gray-400">raw</summary>
                                                    <pre className="mt-1 max-w-md overflow-x-auto whitespace-pre-wrap break-all rounded bg-gray-50 p-2 text-[11px] text-gray-500">
                                                        {JSON.stringify(log.details, null, 2)}
                                                    </pre>
                                                </details>
                                            )}
                                        </td>
                                    </tr>
                                ))}
                            </tbody>
                        </table>
                    </div>
                )}
            </div>
        </div>
    );
}
