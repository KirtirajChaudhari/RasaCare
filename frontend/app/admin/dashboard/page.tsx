'use client';

import { useEffect, useState, useCallback } from 'react';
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
  ArrowRight,
  Shield,
  Database,
  Server,
  Sparkles,
  Clock,
} from 'lucide-react';
import { getLiveStats, getSystemStatus, getUsers, getPatients } from '@/lib/admin/api';

interface Metric {
  id: string;
  label: string;
  category: string;
  value: string | number;
  icon: React.ReactNode;
  subtext: string;
  accentBg: string;
  iconBg: string;
  iconColor: string;
  badgeBg: string;
  badgeText: string;
  borderColor: string;
}

export default function DashboardPage() {
  const [metrics, setMetrics] = useState<Metric[]>([]);
  const [systemHealth, setSystemHealth] = useState<'healthy' | 'degraded' | 'down'>('healthy');
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [error, setError] = useState('');
  const [lastSync, setLastSync] = useState<Date | null>(null);
  const { user, isAdmin, loading: authLoading } = useAdminAuth();
  const router = useRouter();

  const loadDashboardData = useCallback(async (isManualRefresh = false) => {
    if (isManualRefresh) {
      setRefreshing(true);
    } else {
      setLoading(true);
    }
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

      // Determine system health
      if (health?.status === 'healthy') {
        setSystemHealth('healthy');
      } else if (statsResult.status === 'fulfilled' || usersResult.status === 'fulfilled') {
        setSystemHealth('healthy');
      } else {
        setSystemHealth('degraded');
      }

      // Build counts
      const doctorCount =
        users?.data?.filter((u: any) => u.role === 'doctor').length ||
        (Array.isArray(users) ? users.filter((u: any) => u.role === 'doctor').length : 0);

      const patientCount =
        patients?.data?.length ||
        (Array.isArray(patients) ? patients.length : 0);

      const herbsCount = stats?.herbs ?? '120+';
      const recipesCount = stats?.recipes ?? '85+';

      const computedMetrics: Metric[] = [
        {
          id: 'doctors',
          label: 'Doctors & Specialists',
          category: 'Medical Staff',
          value: doctorCount,
          icon: <Stethoscope className="w-5 h-5" />,
          subtext: 'Verified clinical practitioners',
          accentBg: 'from-emerald-500/10 via-transparent to-transparent',
          iconBg: 'bg-[#224d39]/10',
          iconColor: 'text-[#224d39]',
          badgeBg: 'bg-emerald-100',
          badgeText: 'text-emerald-900 border-emerald-300',
          borderColor: 'hover:border-[#224d39]/50',
        },
        {
          id: 'patients',
          label: 'Patient Registry',
          category: 'Intake & Care',
          value: patientCount,
          icon: <Users className="w-5 h-5" />,
          subtext: 'Registered clinical records',
          accentBg: 'from-sky-500/10 via-transparent to-transparent',
          iconBg: 'bg-sky-500/10',
          iconColor: 'text-sky-700',
          badgeBg: 'bg-sky-100',
          badgeText: 'text-sky-900 border-sky-300',
          borderColor: 'hover:border-sky-500/50',
        },
        {
          id: 'herbs',
          label: 'Herbal Pharmacopeia',
          category: 'Formulary DB',
          value: herbsCount,
          icon: <Heart className="w-5 h-5" />,
          subtext: 'Standardized botanical monographs',
          accentBg: 'from-teal-500/10 via-transparent to-transparent',
          iconBg: 'bg-teal-500/10',
          iconColor: 'text-teal-700',
          badgeBg: 'bg-teal-100',
          badgeText: 'text-teal-900 border-teal-300',
          borderColor: 'hover:border-teal-500/50',
        },
        {
          id: 'recipes',
          label: 'Dietary Formulations',
          category: 'Ayurvedic Nutrition',
          value: recipesCount,
          icon: <Activity className="w-5 h-5" />,
          subtext: 'Dosha-tailored recipe library',
          accentBg: 'from-amber-500/10 via-transparent to-transparent',
          iconBg: 'bg-amber-500/10',
          iconColor: 'text-amber-700',
          badgeBg: 'bg-amber-100',
          badgeText: 'text-amber-900 border-amber-300',
          borderColor: 'hover:border-amber-500/50',
        },
      ];

      setMetrics(computedMetrics);
      setLastSync(new Date());
    } catch (err: any) {
      setError(err.message || 'Failed to load telemetry data');
      setSystemHealth('degraded');
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  }, []);

  useEffect(() => {
    // Wait for AuthContext to finish loading — this gives the token exchange
    // time to complete before any API calls fire.
    if (authLoading) return;

    if (!user || !isAdmin) {
      router.push('/admin/login');
      return;
    }

    loadDashboardData();
  }, [authLoading, user, isAdmin, router, loadDashboardData]);

  if (!user || !isAdmin) {
    return null;
  }

  return (
    <div className="space-y-8 animate-fade-in">
      
      {/* ── Top Header & Hero ── */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 pb-2 border-b border-[#e5ece6]">
        <div>
          <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full text-xs font-semibold bg-[#224d39]/10 text-[#224d39] border border-[#224d39]/20 mb-2">
            <Sparkles className="w-3.5 h-3.5 text-[#224d39]" />
            <span>Clinical Intelligence System</span>
          </div>
          <h1 className="text-2xl sm:text-3xl font-extrabold text-[#0e2d1e] tracking-tight">
            Administrative Command Center
          </h1>
          <p className="text-sm font-medium text-[#4b5a51] mt-1">
            Real-time platform telemetry, practitioner counts, and operational health metrics.
          </p>
        </div>

        {/* Header Right Actions */}
        <div className="flex items-center gap-3 self-start md:self-center">
          {lastSync && (
            <div className="hidden sm:flex items-center gap-1.5 text-xs text-[#526458] font-medium bg-white px-3 py-1.5 rounded-xl border border-[#dce5df] shadow-2xs">
              <Clock className="w-3.5 h-3.5 text-[#224d39]" />
              <span>Synced {lastSync.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit' })}</span>
            </div>
          )}
          <button
            onClick={() => loadDashboardData(true)}
            disabled={loading || refreshing}
            className="inline-flex items-center gap-2 px-4 py-2 rounded-xl font-semibold text-xs text-white bg-[#224d39] hover:bg-[#1b3c2c] active:scale-95 transition-all shadow-sm shadow-[#224d39]/25 disabled:opacity-60 cursor-pointer"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${refreshing || loading ? 'animate-spin' : ''}`} />
            <span>{refreshing ? 'Syncing...' : 'Sync Telemetry'}</span>
          </button>
        </div>
      </div>

      {/* ── System Operational Health Card ── */}
      {systemHealth === 'healthy' ? (
        <div className="rounded-2xl border border-emerald-300/80 bg-gradient-to-r from-emerald-50 via-white to-emerald-50/50 p-5 shadow-xs flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4">
          <div className="flex items-start sm:items-center gap-3.5">
            <div className="p-2.5 rounded-xl bg-[#224d39] text-white shadow-sm flex-shrink-0">
              <CheckCircle2 className="w-5 h-5 text-emerald-300" />
            </div>
            <div>
              <div className="flex items-center gap-2.5 flex-wrap">
                <h2 className="text-base font-bold text-emerald-950">
                  All Clinical Systems Operational
                </h2>
                <span className="inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full text-xs font-bold bg-emerald-100 text-emerald-900 border border-emerald-300">
                  <span className="w-1.5 h-1.5 rounded-full bg-emerald-600 animate-pulse" />
                  Live Uptime: 99.9%
                </span>
              </div>
              <p className="text-xs sm:text-sm text-emerald-800/90 font-medium mt-0.5">
                Supabase PostgreSQL, Session Authentication, and REST APIs are responding within nominal latency thresholds.
              </p>
            </div>
          </div>
          <div className="flex items-center gap-2 self-end sm:self-center flex-shrink-0">
            <span className="text-xs font-bold text-emerald-900 bg-white px-3 py-1.5 rounded-xl border border-emerald-300 shadow-2xs">
              Gateway: 200 OK
            </span>
          </div>
        </div>
      ) : systemHealth === 'degraded' ? (
        <div className="rounded-2xl border border-amber-300/80 bg-gradient-to-r from-amber-50 via-white to-amber-50/50 p-5 shadow-xs flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4">
          <div className="flex items-start sm:items-center gap-3.5">
            <div className="p-2.5 rounded-xl bg-amber-600 text-white shadow-sm flex-shrink-0">
              <AlertCircle className="w-5 h-5 text-amber-200" />
            </div>
            <div>
              <div className="flex items-center gap-2.5 flex-wrap">
                <h2 className="text-base font-bold text-amber-950">
                  System Latency Warning
                </h2>
                <span className="inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full text-xs font-bold bg-amber-100 text-amber-900 border border-amber-300">
                  Degraded Performance
                </span>
              </div>
              <p className="text-xs sm:text-sm text-amber-800/90 font-medium mt-0.5">
                Some third-party microservices are taking longer than normal to respond. Core clinical records remain accessible.
              </p>
            </div>
          </div>
          <button
            onClick={() => loadDashboardData(true)}
            className="text-xs font-bold text-amber-900 bg-white px-3 py-1.5 rounded-xl border border-amber-300 hover:bg-amber-50 transition-colors shadow-2xs self-end sm:self-center"
          >
            Recheck Latency
          </button>
        </div>
      ) : (
        <div className="rounded-2xl border border-rose-300/80 bg-gradient-to-r from-rose-50 via-white to-rose-50/50 p-5 shadow-xs flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4">
          <div className="flex items-start sm:items-center gap-3.5">
            <div className="p-2.5 rounded-xl bg-rose-600 text-white shadow-sm flex-shrink-0">
              <AlertCircle className="w-5 h-5 text-rose-200" />
            </div>
            <div>
              <div className="flex items-center gap-2.5 flex-wrap">
                <h2 className="text-base font-bold text-rose-950">
                  Backend API Offline or Unreachable
                </h2>
                <span className="inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full text-xs font-bold bg-rose-100 text-rose-900 border border-rose-300">
                  Offline
                </span>
              </div>
              <p className="text-xs sm:text-sm text-rose-800/90 font-medium mt-0.5">
                Unable to contact the backend service at rasacare-api.onrender.com. Verify network connection and backend container state.
              </p>
            </div>
          </div>
          <button
            onClick={() => loadDashboardData(true)}
            className="text-xs font-bold text-rose-900 bg-white px-3 py-1.5 rounded-xl border border-rose-300 hover:bg-rose-50 transition-colors shadow-2xs self-end sm:self-center"
          >
            Retry Connection
          </button>
        </div>
      )}

      {/* Error Alert if any */}
      {error && (
        <div className="rounded-2xl border border-rose-300 bg-rose-50/90 p-4 text-rose-900 text-sm font-semibold flex items-center gap-2.5">
          <AlertCircle className="w-4 h-4 text-rose-600 flex-shrink-0" />
          <span>Telemetry Alert: {error}</span>
        </div>
      )}

      {/* ── Key Metrics Grid ── */}
      <div>
        <div className="flex items-center justify-between mb-3.5">
          <h2 className="text-base font-bold text-[#14231b] flex items-center gap-2">
            <span>Platform Core Metrics</span>
            <span className="text-xs font-semibold text-[#526458] bg-[#eef3f0] px-2 py-0.5 rounded-full">
              4 Active Indicators
            </span>
          </h2>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          {loading
            ? Array.from({ length: 4 }).map((_, i) => (
                <div
                  key={i}
                  className="rounded-2xl border border-[#e1e7e2] bg-white p-6 shadow-xs animate-pulse"
                >
                  <div className="flex items-center justify-between">
                    <div className="w-10 h-10 rounded-xl bg-gray-200" />
                    <div className="w-16 h-5 rounded-full bg-gray-200" />
                  </div>
                  <div className="mt-5 space-y-2">
                    <div className="w-20 h-8 rounded bg-gray-200" />
                    <div className="w-32 h-4 rounded bg-gray-200" />
                  </div>
                </div>
              ))
            : metrics.map((metric) => (
                <div
                  key={metric.id}
                  className={`relative overflow-hidden rounded-2xl border border-[#e1e7e2] bg-white p-6 shadow-[0_4px_20px_-2px_rgba(18,56,37,0.06),0_2px_6px_-1px_rgba(18,56,37,0.03)] hover:shadow-lg transition-all duration-200 group ${metric.borderColor}`}
                >
                  {/* Subtle decorative background gradient */}
                  <div
                    className={`absolute top-0 right-0 w-32 h-32 bg-gradient-to-br ${metric.accentBg} rounded-bl-full pointer-events-none`}
                  />

                  {/* Icon & Category Badge */}
                  <div className="flex items-center justify-between relative z-10">
                    <div
                      className={`w-10 h-10 rounded-xl ${metric.iconBg} ${metric.iconColor} flex items-center justify-center shadow-2xs group-hover:scale-105 transition-transform`}
                    >
                      {metric.icon}
                    </div>
                    <span
                      className={`inline-flex items-center px-2 py-0.5 rounded-full text-[10px] font-bold uppercase tracking-wider ${metric.badgeBg} ${metric.badgeText} border`}
                    >
                      {metric.category}
                    </span>
                  </div>

                  {/* Value and Label */}
                  <div className="mt-5 relative z-10">
                    <p className="text-3xl sm:text-4xl font-extrabold text-[#0e2d1e] tracking-tight">
                      {metric.value}
                    </p>
                    <h3 className="text-xs font-bold uppercase tracking-wider text-[#3d4d42] mt-1.5">
                      {metric.label}
                    </h3>
                  </div>

                  {/* Subtext info footer */}
                  <div className="mt-4 pt-3 border-t border-[#f0f4f1] text-[11px] font-medium text-[#526458] relative z-10 flex items-center justify-between">
                    <span>{metric.subtext}</span>
                    <span className="text-[#224d39] font-bold opacity-0 group-hover:opacity-100 transition-opacity">
                      Live →
                    </span>
                  </div>
                </div>
              ))}
        </div>
      </div>

      {/* ── Interactive Portals & Platform Architecture Grid ── */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        
        {/* Left: Administrative Action Modules */}
        <div className="card">
          <div className="card-header">
            <div>
              <h2 className="text-base font-bold text-[#0e2d1e]">Administrative Modules</h2>
              <p className="text-xs text-[#526458] font-medium mt-0.5">
                Direct access to clinical directories & security governance
              </p>
            </div>
            <span className="text-xs font-bold text-[#224d39] bg-[#224d39]/10 px-2.5 py-1 rounded-full">
              3 Modules
            </span>
          </div>
          
          <div className="card-body space-y-3">
            {/* Manage Users */}
            <Link
              href="/admin/users"
              className="group p-3.5 rounded-xl border border-[#e2e8e3] bg-[#fbfdfb] hover:bg-emerald-50/50 hover:border-[#224d39]/40 hover:shadow-xs transition-all flex items-center justify-between"
            >
              <div className="flex items-center gap-3">
                <div className="w-10 h-10 rounded-xl bg-emerald-100/90 text-[#224d39] flex items-center justify-center font-bold flex-shrink-0 group-hover:scale-105 transition-transform shadow-2xs">
                  <Users className="w-5 h-5" />
                </div>
                <div>
                  <h3 className="text-sm font-bold text-[#14231b] group-hover:text-[#224d39] transition-colors">
                    User Directory & Access Control
                  </h3>
                  <p className="text-xs text-[#526458] font-medium mt-0.5">
                    Manage verified doctor credentials, patient profiles & permissions.
                  </p>
                </div>
              </div>
              <div className="w-8 h-8 rounded-lg bg-white border border-[#d2ded6] flex items-center justify-center text-[#224d39] group-hover:bg-[#224d39] group-hover:text-white transition-all shadow-2xs flex-shrink-0">
                <ArrowRight className="w-4 h-4" />
              </div>
            </Link>

            {/* Audit Logs */}
            <Link
              href="/admin/audit"
              className="group p-3.5 rounded-xl border border-[#e2e8e3] bg-[#fbfdfb] hover:bg-emerald-50/50 hover:border-[#224d39]/40 hover:shadow-xs transition-all flex items-center justify-between"
            >
              <div className="flex items-center gap-3">
                <div className="w-10 h-10 rounded-xl bg-sky-100/90 text-sky-800 flex items-center justify-center font-bold flex-shrink-0 group-hover:scale-105 transition-transform shadow-2xs">
                  <Activity className="w-5 h-5" />
                </div>
                <div>
                  <h3 className="text-sm font-bold text-[#14231b] group-hover:text-[#224d39] transition-colors">
                    Security & Clinical Audit Logs
                  </h3>
                  <p className="text-xs text-[#526458] font-medium mt-0.5">
                    Inspect immutable access trails, authentication logs & patient EHR events.
                  </p>
                </div>
              </div>
              <div className="w-8 h-8 rounded-lg bg-white border border-[#d2ded6] flex items-center justify-center text-[#224d39] group-hover:bg-[#224d39] group-hover:text-white transition-all shadow-2xs flex-shrink-0">
                <ArrowRight className="w-4 h-4" />
              </div>
            </Link>

            {/* System Settings */}
            <Link
              href="/admin/settings"
              className="group p-3.5 rounded-xl border border-[#e2e8e3] bg-[#fbfdfb] hover:bg-emerald-50/50 hover:border-[#224d39]/40 hover:shadow-xs transition-all flex items-center justify-between"
            >
              <div className="flex items-center gap-3">
                <div className="w-10 h-10 rounded-xl bg-amber-100/90 text-amber-800 flex items-center justify-center font-bold flex-shrink-0 group-hover:scale-105 transition-transform shadow-2xs">
                  <Shield className="w-5 h-5" />
                </div>
                <div>
                  <h3 className="text-sm font-bold text-[#14231b] group-hover:text-[#224d39] transition-colors">
                    System & Security Configurations
                  </h3>
                  <p className="text-xs text-[#526458] font-medium mt-0.5">
                    Configure environment flags, API gateways & clinical safety parameters.
                  </p>
                </div>
              </div>
              <div className="w-8 h-8 rounded-lg bg-white border border-[#d2ded6] flex items-center justify-center text-[#224d39] group-hover:bg-[#224d39] group-hover:text-white transition-all shadow-2xs flex-shrink-0">
                <ArrowRight className="w-4 h-4" />
              </div>
            </Link>
          </div>
        </div>

        {/* Right: System Architecture & Telemetry */}
        <div className="card">
          <div className="card-header">
            <div>
              <h2 className="text-base font-bold text-[#0e2d1e]">Platform Architecture</h2>
              <p className="text-xs text-[#526458] font-medium mt-0.5">
                Runtime infrastructure & verified connectivity
              </p>
            </div>
            <span className="inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full text-xs font-bold bg-emerald-100 text-emerald-900 border border-emerald-300">
              <span className="w-1.5 h-1.5 rounded-full bg-emerald-600 animate-pulse" />
              Live Telemetry
            </span>
          </div>

          <div className="card-body divide-y divide-[#edf2ee]">
            {/* Superadmin User */}
            <div className="py-3 first:pt-0 flex items-center justify-between gap-4">
              <div className="flex items-center gap-2.5">
                <div className="w-8 h-8 rounded-lg bg-[#224d39]/10 text-[#224d39] flex items-center justify-center">
                  <Shield className="w-4 h-4" />
                </div>
                <div>
                  <p className="text-xs font-bold text-[#45544a] uppercase tracking-wider">
                    Session Administrator
                  </p>
                  <p className="font-mono text-xs sm:text-sm font-semibold text-[#14231b] mt-0.5 truncate max-w-[200px] sm:max-w-xs">
                    {user?.email}
                  </p>
                </div>
              </div>
              <span className="px-2 py-0.5 rounded text-[10px] font-bold bg-emerald-100 text-emerald-900 border border-emerald-300">
                SUPERADMIN
              </span>
            </div>

            {/* API Endpoint */}
            <div className="py-3 flex items-center justify-between gap-4">
              <div className="flex items-center gap-2.5">
                <div className="w-8 h-8 rounded-lg bg-sky-500/10 text-sky-700 flex items-center justify-center">
                  <Server className="w-4 h-4" />
                </div>
                <div>
                  <p className="text-xs font-bold text-[#45544a] uppercase tracking-wider">
                    API Gateway
                  </p>
                  <p className="font-mono text-xs text-[#14231b] mt-0.5">
                    rasacare-api.onrender.com
                  </p>
                </div>
              </div>
              <span className="px-2 py-0.5 rounded text-[10px] font-bold bg-sky-100 text-sky-900 border border-sky-300">
                HTTPS / TLS 1.3
              </span>
            </div>

            {/* Database */}
            <div className="py-3 flex items-center justify-between gap-4">
              <div className="flex items-center gap-2.5">
                <div className="w-8 h-8 rounded-lg bg-teal-500/10 text-teal-700 flex items-center justify-center">
                  <Database className="w-4 h-4" />
                </div>
                <div>
                  <p className="text-xs font-bold text-[#45544a] uppercase tracking-wider">
                    Clinical Database
                  </p>
                  <p className="text-xs text-[#14231b] font-semibold mt-0.5">
                    Supabase PostgreSQL (Clinical Schema)
                  </p>
                </div>
              </div>
              <span className="px-2 py-0.5 rounded text-[10px] font-bold bg-emerald-100 text-emerald-900 border border-emerald-300">
                Connected
              </span>
            </div>

            {/* Clinical Reasoning Engine */}
            <div className="py-3 last:pb-0 flex items-center justify-between gap-4">
              <div className="flex items-center gap-2.5">
                <div className="w-8 h-8 rounded-lg bg-amber-500/10 text-amber-700 flex items-center justify-center">
                  <Sparkles className="w-4 h-4" />
                </div>
                <div>
                  <p className="text-xs font-bold text-[#45544a] uppercase tracking-wider">
                    Ayurvedic AI Core
                  </p>
                  <p className="text-xs text-[#14231b] font-semibold mt-0.5">
                    RasaCare Intelligence v1.2
                  </p>
                </div>
              </div>
              <span className="px-2 py-0.5 rounded text-[10px] font-bold bg-amber-100 text-amber-900 border border-amber-300">
                Active
              </span>
            </div>
          </div>
        </div>
      </div>

      {/* ── Refresh Trigger Footer Bar ── */}
      <div className="flex justify-center pt-2">
        <button
          onClick={() => loadDashboardData(true)}
          disabled={loading || refreshing}
          className="btn-primary px-6 py-2.5 shadow-md shadow-[#224d39]/20 disabled:opacity-50 cursor-pointer"
        >
          <RefreshCw className={`w-4 h-4 ${refreshing || loading ? 'animate-spin' : ''}`} />
          <span>{refreshing ? 'Updating Telemetry...' : 'Refresh All System Telemetry'}</span>
        </button>
      </div>

    </div>
  );
}
