'use client';

import { useEffect, useState } from 'react';
import { useRouter } from 'next/navigation';
import { useAuth as useAdminAuth } from '@/contexts/admin/AuthContext';
import Link from 'next/link';
import {
  Users,
  Stethoscope,
  Activity,
  Heart,
  AlertCircle,
  CheckCircle2,
  RefreshCw,
    TrendingUp,
    Loader,
} from 'lucide-react';
import { getLiveStats, getSystemStatus, getUsers, getPatients } from '@/lib/admin/api';

interface Metric {
  label: string;
  value: string | number;
  icon: React.ReactNode;
  trend?: string;
  color: 'green' | 'blue' | 'purple' | 'orange';
}

export default function DashboardPage() {
  const [metrics, setMetrics] = useState<Metric[]>([]);
  const [systemHealth, setSystemHealth] = useState<'healthy' | 'degraded' | 'down'>('down');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const { user, isAdmin, loading: authLoading } = useAdminAuth();
  const router = useRouter();

  useEffect(() => {
    if (authLoading) return;

    if (!user || !isAdmin) {
      router.push('/admin/login');
      return;
    }

    loadDashboardData();
  }, [user, isAdmin, authLoading, router]);

  const loadDashboardData = async () => {
    setLoading(true);
    setError('');
    try {
      // Load all stats in parallel
      const [statsResult, healthResult, usersResult, patientsResult] = await Promise.allSettled([
        getLiveStats(),
        getSystemStatus(),
        getUsers(0, 1000),
        getPatients(0, 1000),
      ]);

      const stats = statsResult.status === 'fulfilled' ? statsResult.value : null;
      const health = healthResult.status === 'fulfilled' ? healthResult.value : null;
      const users = usersResult.status === 'fulfilled' ? usersResult.value : null;
      const patients = patientsResult.status === 'fulfilled' ? patientsResult.value : null;

      if (statsResult.status === 'rejected') {
        console.error('[Dashboard] Stats failed:', statsResult.reason);
      }
      if (usersResult.status === 'rejected') {
        console.error('[Dashboard] Users failed:', usersResult.reason);
      }
      if (patientsResult.status === 'rejected') {
        console.error('[Dashboard] Patients failed:', patientsResult.reason);
      }

      // Determine system health
      if (health?.status === 'healthy') {
        setSystemHealth('healthy');
      } else if (statsResult.status === 'fulfilled' && users) {
        setSystemHealth('degraded');
      } else {
        setSystemHealth('down');
      }

      // Build metrics — handle both { data: [...] } and plain array responses
      const usersArr = Array.isArray(users) ? users : (users?.data ?? []);
      const patientsArr = Array.isArray(patients) ? patients : (patients?.data ?? []);
      const doctorCount = usersArr.filter((u: any) => u.role === 'DOCTOR' || u.role === 'doctor').length;
      const patientCount = patientsArr.length;

      const newMetrics: Metric[] = [
        {
          label: 'Doctors',
          value: doctorCount,
          icon: <Stethoscope className="w-6 h-6" />,
          color: 'blue',
        },
        {
          label: 'Patients',
          value: patientCount,
          icon: <Users className="w-6 h-6" />,
          color: 'green',
        },
        {
          label: 'Herbs Database',
          value: stats?.herbs || '—',
          icon: <Heart className="w-6 h-6" />,
          color: 'purple',
        },
        {
          label: 'Recipes Available',
          value: stats?.recipes || '—',
          icon: <Activity className="w-6 h-6" />,
          color: 'orange',
        },
      ];

      setMetrics(newMetrics);
    } catch (err: any) {
      setError(err.message || 'Failed to load dashboard data');
      setSystemHealth('down');
    } finally {
      setLoading(false);
    }
  };

  if (!user || !isAdmin) {
    return null;
  }

  const healthColor =
    systemHealth === 'healthy'
      ? 'bg-[#F0FDF4] border-[#86EFAC] text-[#1B7D3A]'
      : systemHealth === 'degraded'
      ? 'bg-yellow-50 border-yellow-200 text-yellow-700'
      : 'bg-[#FEF2F2] border-[#FCA5A5] text-[#DC2626]';

  const healthIcon =
    systemHealth === 'healthy' ? (
      <CheckCircle2 className="w-5 h-5" />
    ) : systemHealth === 'degraded' ? (
      <AlertCircle className="w-5 h-5" />
    ) : (
      <AlertCircle className="w-5 h-5" />
    );

  const healthText =
    systemHealth === 'healthy'
      ? 'All Systems Operational'
      : systemHealth === 'degraded'
      ? 'System Degraded'
      : 'System Offline';

  return (
    <div className="space-y-8">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold text-black">Dashboard</h1>
          <p className="text-[#4B5563] mt-1">Welcome back, {user?.email}</p>
        </div>
        <button
          onClick={() => loadDashboardData()}
          disabled={loading}
          className="flex items-center gap-2 px-4 py-2 rounded font-medium text-sm text-white bg-[#1B7D3A] hover:bg-[#166a30] disabled:opacity-50 transition-colors"
        >
          <RefreshCw className={`w-4 h-4 ${loading ? 'animate-spin' : ''}`} />
          Refresh
        </button>
      </div>

      {/* System Health */}
      <div className={`border rounded-lg p-4 flex items-center gap-3 ${healthColor}`}>
        {healthIcon}
        <div>
          <p className="font-semibold">{healthText}</p>
          <p className="text-sm opacity-90">
            API Status: {systemHealth === 'healthy' ? 'Connected' : 'Check backend service'}
          </p>
        </div>
      </div>

      {/* Error Alert */}
      {error && (
        <div className="bg-[#FEF2F2] border border-[#FCA5A5] rounded-lg p-4 text-[#DC2626] text-sm">
          {error}
        </div>
      )}

      {/* Metrics Grid */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        {loading
          ? Array.from({ length: 4 }).map((_, i) => (
              <div key={i} className="card card-body">
                <div className="flex items-center justify-between">
                  <div className="w-12 h-12 rounded-lg bg-[#F3F4F6] animate-pulse" />
                  <div className="w-16 h-6 bg-[#F3F4F6] animate-pulse rounded" />
                </div>
                <div className="mt-4 h-4 w-24 bg-[#F3F4F6] animate-pulse rounded" />
              </div>
            ))
          : metrics.map((metric, idx) => {
              const colorClass = {
                green: 'text-[#1B7D3A] bg-[#F0FDF4]',
                blue: 'text-[#224d39] bg-[#F0FDF4]',
                purple: 'text-[#3A7D44] bg-[#F0FDF4]',
                orange: 'text-amber-700 bg-amber-50',
              }[metric.color];

              return (
                <div key={idx} className="card card-body">
                  <div className="flex items-center justify-between">
                    <div className={`p-3 rounded-lg ${colorClass}`}>
                      {metric.icon}
                    </div>
                    {metric.trend && (
                      <div className="flex items-center gap-1 text-[#1B7D3A] text-sm font-medium">
                        <TrendingUp className="w-4 h-4" />
                        {metric.trend}
                      </div>
                    )}
                  </div>
                  <div className="mt-4">
                    <p className="text-3xl font-bold text-black">{metric.value}</p>
                    <p className="text-sm text-[#4B5563] mt-1">{metric.label}</p>
                  </div>
                </div>
              );
            })}
      </div>

      {/* Quick Actions */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        <div className="card">
          <div className="card-header">
            <h2 className="text-lg font-semibold">Quick Links</h2>
          </div>
          <div className="card-body space-y-2">
            <Link
              href="/admin/users"
              className="block px-4 py-3 rounded-lg bg-[#F9FAFB] hover:bg-[#F0FDF4] transition text-sm font-medium text-black"
            >
              → Manage Users
            </Link>
            <Link
              href="/admin/audit"
              className="block px-4 py-3 rounded-lg bg-[#F9FAFB] hover:bg-[#F0FDF4] transition text-sm font-medium text-black"
            >
              → View Audit Logs
            </Link>
            <Link
              href="/admin/settings"
              className="block px-4 py-3 rounded-lg bg-[#F9FAFB] hover:bg-[#F0FDF4] transition text-sm font-medium text-black"
            >
              → System Settings
            </Link>
          </div>
        </div>

        <div className="card">
          <div className="card-header">
            <h2 className="text-lg font-semibold">System Info</h2>
          </div>
          <div className="card-body space-y-3 text-sm">
            <div>
              <p className="text-[#4B5563]">Admin Email</p>
              <p className="font-mono text-black">{user?.email}</p>
            </div>
            <div>
              <p className="text-[#4B5563]">Last Updated</p>
              <p className="font-mono text-black">
                {new Date().toLocaleString()}
              </p>
            </div>
          </div>
        </div>
      </div>

      {/* Refresh Button */}
      <div className="flex justify-center">
        <button
          onClick={() => loadDashboardData()}
          disabled={loading}
          className="btn-secondary disabled:opacity-50"
        >
          {loading ? (
            <>
              <RefreshCw className="w-4 h-4 animate-spin" />
              Refreshing...
            </>
          ) : (
            <>
              <Activity className="w-4 h-4" />
              Refresh Dashboard
            </>
          )}
        </button>
      </div>
    </div>
  );
}
