'use client';

import { useEffect, useState } from 'react';
import { useRouter } from 'next/navigation';
import { useAuth } from '@/contexts/admin/AuthContext';
import { getSystemStatus } from '@/lib/admin/api';
import {
  Settings,
  Server,
  Database,
  AlertCircle,
  CheckCircle2,
  Loader,
  Copy,
  ExternalLink,
} from 'lucide-react';

interface SystemInfo {
  status: string;
  service: string;
  version: string;
  uptime?: number;
  database?: string;
  timestamp?: string;
}

export default function SettingsPage() {
  const [systemInfo, setSystemInfo] = useState<SystemInfo | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [copied, setCopied] = useState(false);
  const { user, isAdmin } = useAuth();
  const router = useRouter();

  useEffect(() => {
    if (!user || !isAdmin) {
      router.push('/login');
      return;
    }

    loadSystemInfo();
    const interval = setInterval(loadSystemInfo, 30000); // Refresh every 30s
    return () => clearInterval(interval);
  }, [user, isAdmin, router]);

  const loadSystemInfo = async () => {
    setError('');
    try {
      const info = await getSystemStatus();
      setSystemInfo(info);
      setLoading(false);
    } catch (err: any) {
      setError('Unable to connect to API. Please check backend status.');
      setLoading(false);
    }
  };

  const copyToClipboard = (text: string) => {
    navigator.clipboard.writeText(text);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  if (!user || !isAdmin) {
    return null;
  }

  const envVars = {
    API_BASE_URL: process.env.NEXT_PUBLIC_API_BASE_URL || 'https://rasacare-api.onrender.com',
    SUPABASE_URL: process.env.NEXT_PUBLIC_SUPABASE_URL || 'Not configured',
    ADMIN_EMAIL: process.env.NEXT_PUBLIC_ADMIN_EMAIL || 'introvertkirtiraj@gmail.com',
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div>
        <h1 className="text-3xl font-bold text-gray-900 flex items-center gap-2">
          <Settings className="w-8 h-8 text-brand-green" />
          System Settings
        </h1>
        <p className="text-gray-600 mt-1">Configuration and system information</p>
      </div>

      {/* Error Alert */}
      {error && (
        <div className="bg-red-50 border border-red-200 rounded-lg p-4 flex gap-3">
          <AlertCircle className="w-5 h-5 text-red-600 flex-shrink-0 mt-0.5" />
          <div className="text-sm text-red-700">{error}</div>
        </div>
      )}

      {/* Backend Status */}
      <div className="card">
        <div className="card-header">
          <div className="flex items-center justify-between">
            <h2 className="text-lg font-semibold flex items-center gap-2">
              <Server className="w-5 h-5" />
              Backend Service
            </h2>
            {loading ? (
              <Loader className="w-4 h-4 animate-spin text-gray-400" />
            ) : systemInfo?.status === 'healthy' ? (
              <CheckCircle2 className="w-5 h-5 text-green-600" />
            ) : (
              <AlertCircle className="w-5 h-5 text-red-600" />
            )}
          </div>
        </div>
        <div className="card-body">
          {loading ? (
            <div className="py-8 flex items-center justify-center">
              <Loader className="w-6 h-6 text-gray-400 animate-spin" />
              <p className="text-gray-600 ml-2">Loading system info...</p>
            </div>
          ) : systemInfo ? (
            <dl className="space-y-4">
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <dt className="text-sm font-medium text-gray-600">Status</dt>
                  <dd className="mt-1">
                    <span
                      className={`badge ${
                        systemInfo.status === 'healthy'
                          ? 'badge-success'
                          : 'badge-danger'
                      } capitalize`}
                    >
                      {systemInfo.status}
                    </span>
                  </dd>
                </div>
                <div>
                  <dt className="text-sm font-medium text-gray-600">Service</dt>
                  <dd className="mt-1 font-mono text-sm">
                    {systemInfo.service}
                  </dd>
                </div>
              </div>
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <dt className="text-sm font-medium text-gray-600">Version</dt>
                  <dd className="mt-1 font-mono text-sm">
                    {systemInfo.version}
                  </dd>
                </div>
                <div>
                  <dt className="text-sm font-medium text-gray-600">
                    Last Check
                  </dt>
                  <dd className="mt-1 text-sm text-gray-600">
                    {new Date().toLocaleTimeString()}
                  </dd>
                </div>
              </div>
            </dl>
          ) : (
            <p className="text-gray-600">Unable to load system information</p>
          )}
        </div>
      </div>

      {/* Environment Variables */}
      <div className="card">
        <div className="card-header">
          <h2 className="text-lg font-semibold flex items-center gap-2">
            <Database className="w-5 h-5" />
            Environment Configuration
          </h2>
        </div>
        <div className="card-body space-y-4">
          {Object.entries(envVars).map(([key, value]) => (
            <div key={key} className="border border-gray-200 rounded-lg p-4">
              <div className="flex items-center justify-between mb-2">
                <p className="text-sm font-medium text-gray-700">{key}</p>
                <button
                  onClick={() => copyToClipboard(value)}
                  className="text-xs text-gray-600 hover:text-gray-900 transition flex items-center gap-1"
                >
                  {copied && key === 'API_BASE_URL' ? (
                    <>
                      <CheckCircle2 className="w-3 h-3" />
                      Copied
                    </>
                  ) : (
                    <>
                      <Copy className="w-3 h-3" />
                      Copy
                    </>
                  )}
                </button>
              </div>
              <p className="font-mono text-sm text-gray-600 break-all">
                {value}
              </p>
            </div>
          ))}
        </div>
      </div>

      {/* Documentation */}
      <div className="card">
        <div className="card-header">
          <h2 className="text-lg font-semibold">Documentation & Resources</h2>
        </div>
        <div className="card-body space-y-2">
          <a
            href="https://rasacare.onrender.com"
            target="_blank"
            rel="noopener noreferrer"
            className="flex items-center gap-2 p-3 rounded-lg bg-gray-50 hover:bg-gray-100 transition text-sm text-gray-700"
          >
            <ExternalLink className="w-4 h-4" />
            Main Application (rasacare.onrender.com)
          </a>
          <a
            href={`${envVars.API_BASE_URL}/docs`}
            target="_blank"
            rel="noopener noreferrer"
            className="flex items-center gap-2 p-3 rounded-lg bg-gray-50 hover:bg-gray-100 transition text-sm text-gray-700"
          >
            <ExternalLink className="w-4 h-4" />
            API Documentation (Swagger)
          </a>
          <a
            href={`${envVars.API_BASE_URL}/redoc`}
            target="_blank"
            rel="noopener noreferrer"
            className="flex items-center gap-2 p-3 rounded-lg bg-gray-50 hover:bg-gray-100 transition text-sm text-gray-700"
          >
            <ExternalLink className="w-4 h-4" />
            API ReDoc
          </a>
        </div>
      </div>

      {/* Refresh Button */}
      <div className="flex justify-center">
        <button
          onClick={loadSystemInfo}
          disabled={loading}
          className="btn-secondary disabled:opacity-50"
        >
          {loading ? (
            <>
              <Loader className="w-4 h-4 animate-spin" />
              Checking...
            </>
          ) : (
            <>
              <Server className="w-4 h-4" />
              Refresh System Status
            </>
          )}
        </button>
      </div>

      {/* Deployment Info */}
      <div className="bg-blue-50 border border-blue-200 rounded-lg p-4">
        <p className="text-sm text-blue-900 font-medium">Deployment Information</p>
        <p className="text-sm text-blue-800 mt-2">
          This admin portal is deployed at <code className="bg-blue-100 px-1 py-0.5 rounded">admin.rasacare.app</code>
        </p>
        <p className="text-sm text-blue-800 mt-2">
          Main application is at{' '}
          <code className="bg-blue-100 px-1 py-0.5 rounded">rasacare.onrender.com</code>
        </p>
      </div>
    </div>
  );
}
