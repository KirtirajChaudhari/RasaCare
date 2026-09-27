'use client';

import { useEffect, useState } from 'react';
import { useRouter } from 'next/navigation';
import { useAuth } from '@/contexts/admin/AuthContext';
import { getAuditLogs } from '@/lib/admin/api';
import {
  Activity,
  Search,
  RefreshCw,
  Loader,
  AlertCircle,
  Filter,
} from 'lucide-react';

interface AuditLog {
  id: string;
  user_id: string | null;
  action: string;
  timestamp: string;
  details?: Record<string, any>;
}

const actionColors: Record<string, string> = {
  login: 'badge-success',
  logout: 'badge-info',
  create_user: 'badge-info',
  update_user: 'badge-warning',
  delete_user: 'badge-danger',
  view_patient: 'badge-info',
  generate_diet: 'badge-success',
  default: 'badge-info',
};

export default function AuditPage() {
  const [logs, setLogs] = useState<AuditLog[]>([]);
  const [actionFilter, setActionFilter] = useState('');
  const [search, setSearch] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [offset, setOffset] = useState(0);
  const { user, isAdmin } = useAuth();
  const router = useRouter();

  useEffect(() => {
    if (!user || !isAdmin) {
      router.push('/login');
      return;
    }

    loadLogs();
  }, [user, isAdmin, router, actionFilter, offset]);

  const loadLogs = async () => {
    setLoading(true);
    setError('');
    try {
      const data = await getAuditLogs(actionFilter || undefined, 50, offset);
      setLogs(data || []);
    } catch (err: any) {
      setError(err.message || 'Failed to load audit logs');
    } finally {
      setLoading(false);
    }
  };

  if (!user || !isAdmin) {
    return null;
  }

  const filteredLogs = logs.filter((log) =>
    search === ''
      ? true
      : log.user_id?.includes(search) ||
        log.action.toLowerCase().includes(search.toLowerCase())
  );

  return (
    <div className="space-y-6">
      {/* Header */}
      <div>
        <h1 className="text-3xl font-bold text-gray-900 flex items-center gap-2">
          <Activity className="w-8 h-8 text-brand-green" />
          Audit Logs
        </h1>
        <p className="text-gray-600 mt-1">System activity and user actions</p>
      </div>

      {/* Filters */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <div>
          <label className="block text-sm font-medium text-gray-700 mb-1">
            <Filter className="inline w-4 h-4 mr-1" />
            Action Filter
          </label>
          <select
            value={actionFilter}
            onChange={(e) => {
              setActionFilter(e.target.value);
              setOffset(0);
            }}
            className="w-full px-4 py-2 border border-gray-200 rounded-lg focus:outline-none focus:ring-2 focus:ring-brand-green"
          >
            <option value="">All Actions</option>
            <option value="login">Login</option>
            <option value="logout">Logout</option>
            <option value="create_user">Create User</option>
            <option value="update_user">Update User</option>
            <option value="delete_user">Delete User</option>
            <option value="view_patient">View Patient</option>
            <option value="generate_diet">Generate Diet</option>
          </select>
        </div>

        <div>
          <label className="block text-sm font-medium text-gray-700 mb-1">
            <Search className="inline w-4 h-4 mr-1" />
            Search
          </label>
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search by user ID or action..."
            className="w-full px-4 py-2 border border-gray-200 rounded-lg focus:outline-none focus:ring-2 focus:ring-brand-green"
          />
        </div>

        <div className="flex items-end">
          <button
            onClick={() => {
              setOffset(0);
              loadLogs();
            }}
            disabled={loading}
            className="w-full btn-secondary disabled:opacity-50"
          >
            {loading ? (
              <>
                <Loader className="w-4 h-4 animate-spin" />
                Refreshing...
              </>
            ) : (
              <>
                <RefreshCw className="w-4 h-4" />
                Refresh
              </>
            )}
          </button>
        </div>
      </div>

      {/* Error Alert */}
      {error && (
        <div className="bg-red-50 border border-red-200 rounded-lg p-4 flex gap-3">
          <AlertCircle className="w-5 h-5 text-red-600 flex-shrink-0 mt-0.5" />
          <div className="text-sm text-red-700">{error}</div>
        </div>
      )}

      {/* Logs */}
      <div className="card">
        {loading ? (
          <div className="card-body py-12 flex items-center justify-center">
            <Loader className="w-6 h-6 text-gray-400 animate-spin" />
            <p className="text-gray-600 ml-2">Loading audit logs...</p>
          </div>
        ) : filteredLogs.length === 0 ? (
          <div className="card-body py-12 text-center">
            <p className="text-gray-500">No audit logs found</p>
          </div>
        ) : (
          <div className="divide-y divide-gray-200">
            {filteredLogs.map((log) => {
              const badgeClass = actionColors[log.action] || actionColors.default;
              const timestamp = new Date(log.timestamp);

              return (
                <div
                  key={log.id}
                  className="px-6 py-4 hover:bg-gray-50 transition"
                >
                  <div className="flex items-start justify-between">
                    <div className="flex-1">
                      <div className="flex items-center gap-3">
                        <span className={`badge ${badgeClass} uppercase text-xs`}>
                          {log.action}
                        </span>
                        <span className="text-sm font-medium text-gray-900">
                          {log.user_id || 'System'}
                        </span>
                      </div>

                      <div className="mt-2 text-sm text-gray-600">
                        {timestamp.toLocaleString()}
                      </div>

                      {log.details && Object.keys(log.details).length > 0 && (
                        <div className="mt-3 bg-gray-50 rounded p-2 text-xs text-gray-600 font-mono overflow-x-auto">
                          <pre>{JSON.stringify(log.details, null, 2)}</pre>
                        </div>
                      )}
                    </div>
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </div>

      {/* Pagination */}
      <div className="flex justify-between items-center">
        <p className="text-sm text-gray-600">
          Showing {filteredLogs.length} of {logs.length} logs
        </p>
        <div className="flex gap-2">
          <button
            onClick={() => setOffset(Math.max(0, offset - 50))}
            disabled={offset === 0 || loading}
            className="btn-secondary disabled:opacity-50"
          >
            ← Previous
          </button>
          <button
            onClick={() => setOffset(offset + 50)}
            disabled={logs.length < 50 || loading}
            className="btn-secondary disabled:opacity-50"
          >
            Next →
          </button>
        </div>
      </div>
    </div>
  );
}
