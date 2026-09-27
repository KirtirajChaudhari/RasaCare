'use client';

import { usePathname } from 'next/navigation';
import { Navigation } from '@/components/admin/Navigation';

export function AdminShell({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const isLoginPage = pathname === '/admin/login';

  if (isLoginPage) {
    return <>{children}</>;
  }

  return (
    <div className="min-h-screen bg-[#f4f7f5] text-[#141210] flex flex-col font-sans antialiased selection:bg-[#224d39]/20 selection:text-[#0e2d1e]">
      <Navigation />
      <main className="flex-1 mx-auto w-full max-w-7xl px-4 sm:px-6 lg:px-8 py-6 sm:py-8">
        {children}
      </main>
      <footer className="border-t border-[#e2e8e3] py-5 text-center text-xs text-[#526458] bg-white/70 backdrop-blur-sm mt-auto">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 flex flex-col sm:flex-row items-center justify-between gap-3">
          <div className="flex items-center gap-2">
            <span className="font-semibold text-[#1c2c22]">RasaCare Clinical Intelligence</span>
            <span className="text-[#a0b0a5]">•</span>
            <span className="text-[#526458]">Administrative Console</span>
          </div>
          <div className="flex items-center gap-3 text-[11px] text-[#526458]">
            <span className="inline-flex items-center gap-1.5 font-medium text-emerald-800">
              <span className="w-1.5 h-1.5 rounded-full bg-emerald-600 animate-pulse" />
              PHI & HIPAA Secure
            </span>
            <span className="text-[#a0b0a5]">•</span>
            <span>RasaCare Engine v1.2</span>
          </div>
        </div>
      </footer>
    </div>
  );
}
