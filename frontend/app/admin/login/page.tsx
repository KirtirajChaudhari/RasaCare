'use client';

import { useState, useEffect } from 'react';
import { useRouter } from 'next/navigation';
import { useAuth } from '@/contexts/admin/AuthContext';
import { Mail, Lock, Eye, EyeOff, ShieldAlert, Loader } from 'lucide-react';

function GitHubIcon() {
  return (
    <svg viewBox="0 0 24 24" className="h-4 w-4 flex-shrink-0" fill="currentColor">
      <path d="M12 0c-6.626 0-12 5.373-12 12 0 5.302 3.438 9.8 8.207 11.387.599.111.793-.261.793-.577v-2.234c-3.338.726-4.033-1.416-4.033-1.416-.546-1.387-1.333-1.756-1.333-1.756-1.089-.745.083-.729.083-.729 1.205.084 1.839 1.237 1.839 1.237 1.07 1.834 2.807 1.304 3.492.997.107-.775.418-1.305.762-1.604-2.665-.305-5.467-1.334-5.467-5.931 0-1.311.469-2.381 1.236-3.221-.124-.303-.535-1.524.117-3.176 0 0 1.008-.322 3.301 1.23.957-.266 1.983-.399 3.003-.404 1.02.005 2.047.138 3.006.404 2.291-1.552 3.297-1.23 3.297-1.23.653 1.653.242 2.874.118 3.176.77.84 1.235 1.911 1.235 3.221 0 4.609-2.807 5.624-5.479 5.921.43.372.823 1.102.823 2.222v3.293c0 .319.192.694.801.576 4.765-1.589 8.199-6.086 8.199-11.386 0-6.627-5.373-12-12-12z" />
    </svg>
  );
}

export default function LoginPage() {
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);
  const [gitHubLoading, setGitHubLoading] = useState(false);
  const [showPassword, setShowPassword] = useState(false);
  const [mounted, setMounted] = useState(false);

  const router = useRouter();
  const { user, isAdmin, login, signInWithGitHub } = useAuth();

  useEffect(() => {
    setMounted(true);
    if (user && isAdmin) {
      router.push('/admin/dashboard');
    }
  }, [user, isAdmin, router]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    setLoading(true);
    try {
      const result = await login(email, password);
      if (result.error) {
        setError(result.error.message || 'Login failed. Please try again.');
      } else {
        router.push('/admin/dashboard');
      }
    } catch (err: any) {
      setError(err.message || 'An error occurred');
    } finally {
      setLoading(false);
    }
  };

  const handleGitHubLogin = async () => {
    setError('');
    setGitHubLoading(true);
    try {
      const { error } = await signInWithGitHub();
      if (error) {
        setError(error.message || 'GitHub login failed');
      }
    } catch (err: any) {
      setError(err.message || 'An error occurred');
    } finally {
      setGitHubLoading(false);
    }
  };

  // Loading skeleton — matches brand background
  if (!mounted) {
    return (
      <div className="flex items-center justify-center min-h-screen" style={{ background: '#0b2c1e' }}>
        <Loader className="w-8 h-8 animate-spin" style={{ color: 'rgba(255,255,255,.3)' }} />
      </div>
    );
  }

  return (
    <div
      className="relative flex items-center justify-center min-h-screen px-4 overflow-hidden"
      style={{ background: '#0b2c1e' }}
    >
      {/* Ambient glow orbs — matches main app auth pages */}
      <div
        aria-hidden="true"
        className="pointer-events-none absolute -top-24 -right-24 w-[320px] h-[320px] rounded-full"
        style={{ background: 'radial-gradient(circle, rgba(251,191,36,.14) 0%, transparent 60%)' }}
      />
      <div
        aria-hidden="true"
        className="pointer-events-none absolute -bottom-20 -left-16 w-[260px] h-[260px] rounded-full"
        style={{ background: 'radial-gradient(circle, rgba(45,140,82,.18) 0%, transparent 60%)' }}
      />

      <div className="relative z-10 w-full max-w-md">

        {/* ── Brand header ── */}
        <div className="text-center mb-8">
          <div
            className="w-[60px] h-[60px] rounded-2xl mx-auto mb-4 flex items-center justify-center text-[22px] font-bold text-white"
            style={{
              background: 'linear-gradient(135deg, #224d39, #3A7D44)',
              boxShadow: '0 8px 24px rgba(34,77,57,.38)',
            }}
          >
            RC
          </div>
          <h1 className="text-[28px] font-bold leading-tight mb-1" style={{ color: '#fff8ef' }}>
            RasaCare Admin
          </h1>
          <p className="text-[13px]" style={{ color: 'rgba(216,240,224,.50)' }}>
            Clinical Administration Portal
          </p>
        </div>

        {/* ── Security notice ── */}
        <div
          className="rounded-xl p-4 mb-5 flex gap-3"
          style={{
            background: 'rgba(251,191,36,.09)',
            border: '1px solid rgba(251,191,36,.24)',
          }}
        >
          <ShieldAlert className="w-5 h-5 flex-shrink-0 mt-0.5" style={{ color: '#FBBF24' }} />
          <div>
            <p className="text-[13px] font-semibold" style={{ color: '#FDE68A' }}>Admin Access Only</p>
            <p className="text-[12px] mt-0.5 leading-relaxed" style={{ color: 'rgba(253,230,138,.60)' }}>
              Only the authorized administrator can access this portal.
            </p>
          </div>
        </div>

        {/* ── Login card ── */}
        <div
          className="rounded-2xl p-7 space-y-4"
          style={{
            background: '#ffffff',
            boxShadow: '0 32px 80px rgba(14,45,30,.28), 0 8px 24px rgba(14,45,30,.14)',
          }}
        >
          {/* Error */}
          {error && (
            <div className="rounded-xl border border-red-200 bg-red-50 px-3.5 py-2.5 text-[13px] text-red-700">
              {error}
            </div>
          )}

          <form onSubmit={handleSubmit} className="space-y-4">
            {/* Email */}
            <div>
              <label className="block text-[12px] font-semibold text-gray-700 uppercase tracking-[0.06em] mb-1.5">
                Email address
              </label>
              <div className="relative">
                <Mail className="absolute left-3.5 top-1/2 -translate-y-1/2 w-[15px] h-[15px] text-gray-400 pointer-events-none" />
                <input
                  type="email"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="admin@rasacare.app"
                  required
                  disabled={loading}
                  className="h-11 w-full rounded-xl border-[1.5px] border-gray-200 bg-gray-50 pl-[38px] pr-4 text-[13.5px] text-gray-800 outline-none transition-all placeholder:text-gray-300 focus:border-[#224d39] focus:bg-white focus:shadow-[0_0_0_3px_rgba(34,77,57,.08)]"
                />
              </div>
            </div>

            {/* Password */}
            <div>
              <label className="block text-[12px] font-semibold text-gray-700 uppercase tracking-[0.06em] mb-1.5">
                Password
              </label>
              <div className="relative">
                <Lock className="absolute left-3.5 top-1/2 -translate-y-1/2 w-[15px] h-[15px] text-gray-400 pointer-events-none" />
                <input
                  type={showPassword ? 'text' : 'password'}
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="••••••••"
                  required
                  disabled={loading}
                  className="h-11 w-full rounded-xl border-[1.5px] border-gray-200 bg-gray-50 pl-[38px] pr-10 text-[13.5px] text-gray-800 outline-none transition-all placeholder:text-gray-300 focus:border-[#224d39] focus:bg-white focus:shadow-[0_0_0_3px_rgba(34,77,57,.08)]"
                />
                <button
                  type="button"
                  onClick={() => setShowPassword(!showPassword)}
                  tabIndex={-1}
                  aria-label={showPassword ? 'Hide password' : 'Show password'}
                  className="absolute right-3 top-1/2 -translate-y-1/2 p-0.5 text-gray-400 hover:text-gray-600 transition-colors"
                >
                  {showPassword ? <EyeOff className="w-[15px] h-[15px]" /> : <Eye className="w-[15px] h-[15px]" />}
                </button>
              </div>
            </div>

            {/* Submit */}
            <button
              type="submit"
              disabled={loading || !email || !password}
              className="mt-1 h-12 w-full rounded-xl border-0 text-white text-[14px] font-bold flex items-center justify-center gap-2 transition-all hover:-translate-y-px hover:shadow-[0_6px_18px_rgba(34,77,57,.32)] disabled:opacity-60 disabled:cursor-not-allowed disabled:transform-none"
              style={{
                background: '#224d39',
                boxShadow: '0 4px 12px rgba(34,77,57,.26)',
              }}
            >
              {loading ? (
                <>
                  <Loader className="w-4 h-4 animate-spin" />
                  Signing in…
                </>
              ) : (
                'Sign in to Admin Portal'
              )}
            </button>
          </form>

          {/* Divider */}
          <div className="relative">
            <div className="absolute inset-0 flex items-center">
              <div className="w-full border-t border-gray-100" />
            </div>
            <div className="relative flex justify-center">
              <span className="bg-white px-3 text-[11px] text-gray-500 font-medium">or continue with</span>
            </div>
          </div>

          {/* GitHub */}
          <button
            type="button"
            onClick={handleGitHubLogin}
            disabled={gitHubLoading}
            className="h-11 w-full rounded-xl border-[1.5px] border-gray-200 bg-white text-[13px] font-medium text-gray-700 flex items-center justify-center gap-2.5 transition-all hover:border-gray-300 hover:bg-gray-50 hover:shadow-[0_1px_6px_rgba(0,0,0,.06)] disabled:opacity-60 disabled:cursor-not-allowed"
          >
            <GitHubIcon />
            {gitHubLoading ? 'Redirecting…' : 'Sign in with GitHub'}
          </button>
        </div>

        {/* Footer */}
        <p className="mt-6 text-center text-[11px]" style={{ color: 'rgba(216,240,224,.28)' }}>
          Unauthorized access is prohibited. All activities are logged.
        </p>
      </div>
    </div>
  );
}
