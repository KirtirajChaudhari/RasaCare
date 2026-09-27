'use client';

import Link from 'next/link';
import { useRouter, usePathname } from 'next/navigation';
import { useAuth } from '@/contexts/admin/AuthContext';
import {
  LayoutDashboard,
  Users,
  LogOut,
  Settings,
  Activity,
  Menu,
  X,
  ShieldCheck,
} from 'lucide-react';
import { useState } from 'react';
import { RasaSutraMark } from '@/components/shared/RasaCareLogo';

const navItems = [
  { href: '/admin/dashboard', label: 'Dashboard', icon: LayoutDashboard },
  { href: '/admin/users', label: 'Users', icon: Users },
  { href: '/admin/audit', label: 'Audit Logs', icon: Activity },
  { href: '/admin/settings', label: 'Settings', icon: Settings },
];

export function Navigation() {
  const { user, logout, isAdmin, loading } = useAuth();
  const router = useRouter();
  const pathname = usePathname();
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);

  // Never render navigation on the login page
  if (pathname === '/admin/login') {
    return null;
  }

  const handleLogout = async () => {
    await logout();
    router.push('/admin/login');
  };

  if (loading) {
    return (
      <header className="border-b border-[#1b4330] bg-[#0e2d1e] shadow-md sticky top-0 z-50">
        <div className="mx-auto flex h-16 max-w-7xl items-center justify-between px-4 sm:px-6 lg:px-8">
          <div className="flex items-center gap-3">
            <div className="h-9 w-9 rounded-xl bg-white/10 animate-pulse" />
            <div className="h-5 w-32 bg-white/10 rounded animate-pulse" />
          </div>
          <div className="h-8 w-24 bg-white/10 rounded animate-pulse" />
        </div>
      </header>
    );
  }

  if (!user || !isAdmin) {
    return null;
  }

  const initials = user?.email
    ? user.email.slice(0, 2).toUpperCase()
    : 'AD';

  return (
    <header className="border-b border-[#1b4330] bg-[#0e2d1e] text-white shadow-md sticky top-0 z-50">
      <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
        <div className="flex h-16 items-center justify-between gap-4">
          
          {/* Logo & Brand Identity */}
          <Link
            href="/admin/dashboard"
            className="flex items-center gap-3 group focus:outline-none"
          >
            <div className="w-9 h-9 rounded-xl bg-gradient-to-br from-[#224d39] to-[#123825] border border-emerald-400/30 flex items-center justify-center p-1 shadow-inner group-hover:scale-105 transition-transform">
              <RasaSutraMark size={22} onDark={true} />
            </div>
            <div className="flex flex-col">
              <div className="flex items-center gap-2">
                <span className="font-bold text-base tracking-tight text-white group-hover:text-emerald-200 transition-colors">
                  RasaCare
                </span>
                <span className="px-2 py-0.5 rounded-full text-[10px] font-bold uppercase tracking-wider bg-amber-400/20 text-amber-300 border border-amber-400/40">
                  Admin
                </span>
              </div>
              <span className="text-[10px] font-medium text-emerald-200/60 -mt-0.5 hidden sm:inline tracking-wide">
                Clinical Intelligence Console
              </span>
            </div>
          </Link>

          {/* Desktop Navigation */}
          <nav className="hidden md:flex items-center gap-1.5" aria-label="Main Navigation">
            {navItems.map((item) => {
              const Icon = item.icon;
              const isActive =
                pathname === item.href ||
                (item.href !== '/admin/dashboard' && pathname.startsWith(item.href));

              return (
                <Link
                  key={item.href}
                  href={item.href}
                  className={`inline-flex items-center gap-2 px-3.5 py-2 rounded-xl text-xs font-semibold tracking-wide transition-all ${
                    isActive
                      ? 'bg-[#224d39] text-white shadow-sm border border-emerald-400/30'
                      : 'text-emerald-100/75 hover:text-white hover:bg-white/[0.08]'
                  }`}
                >
                  <Icon className={`w-4 h-4 ${isActive ? 'text-amber-300' : 'text-emerald-300/80'}`} />
                  {item.label}
                </Link>
              );
            })}
          </nav>

          {/* User Profile & Actions */}
          <div className="flex items-center gap-3">
            {/* User Pill */}
            <div className="hidden sm:flex items-center gap-2.5 px-3 py-1.5 rounded-xl bg-white/[0.06] border border-emerald-500/20">
              <div className="w-7 h-7 rounded-lg bg-[#224d39] text-emerald-200 border border-emerald-400/30 flex items-center justify-center text-xs font-bold font-mono">
                {initials}
              </div>
              <div className="flex flex-col text-left">
                <span className="text-xs font-medium text-emerald-100/90 leading-tight max-w-[140px] truncate" title={user?.email}>
                  {user?.email}
                </span>
                <span className="text-[9px] font-bold uppercase tracking-wider text-amber-300 flex items-center gap-1">
                  <ShieldCheck className="w-2.5 h-2.5 text-amber-400" />
                  Superadmin
                </span>
              </div>
            </div>

            {/* Logout Button */}
            <button
              onClick={handleLogout}
              className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl text-xs font-semibold text-rose-200 bg-rose-950/40 border border-rose-800/50 hover:bg-rose-900/60 hover:text-white transition-all shadow-2xs active:scale-95"
              title="Sign out of Admin Portal"
            >
              <LogOut className="w-3.5 h-3.5 text-rose-300" />
              <span className="hidden sm:inline">Logout</span>
            </button>

            {/* Mobile Menu Toggle Button */}
            <button
              onClick={() => setMobileMenuOpen(!mobileMenuOpen)}
              className="md:hidden p-2 rounded-xl text-emerald-200 hover:text-white hover:bg-white/10 transition-colors focus:outline-none"
              aria-label="Toggle navigation menu"
            >
              {mobileMenuOpen ? <X className="w-5 h-5" /> : <Menu className="w-5 h-5" />}
            </button>
          </div>
        </div>

        {/* Mobile Navigation Drawer */}
        {mobileMenuOpen && (
          <div className="md:hidden py-3 border-t border-[#1b4330] space-y-1 animate-fade-in">
            {navItems.map((item) => {
              const Icon = item.icon;
              const isActive =
                pathname === item.href ||
                (item.href !== '/admin/dashboard' && pathname.startsWith(item.href));

              return (
                <Link
                  key={item.href}
                  href={item.href}
                  onClick={() => setMobileMenuOpen(false)}
                  className={`flex items-center gap-3 px-3.5 py-2.5 rounded-xl text-sm font-semibold transition-all ${
                    isActive
                      ? 'bg-[#224d39] text-white shadow-sm border border-emerald-400/30'
                      : 'text-emerald-100/75 hover:bg-white/[0.08] hover:text-white'
                  }`}
                >
                  <Icon className={`w-4 h-4 ${isActive ? 'text-amber-300' : 'text-emerald-300/80'}`} />
                  {item.label}
                </Link>
              );
            })}
            <div className="pt-2 px-3 pb-1 border-t border-white/10 flex items-center justify-between text-xs text-emerald-200/70">
              <span className="truncate">{user?.email}</span>
              <span className="px-2 py-0.5 rounded text-[10px] font-bold bg-amber-400/20 text-amber-300">
                SUPERADMIN
              </span>
            </div>
          </div>
        )}
      </div>
    </header>
  );
}
