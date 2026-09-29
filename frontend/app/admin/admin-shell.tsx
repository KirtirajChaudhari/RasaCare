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
    <div className="rc-admin min-h-screen bg-white text-black flex flex-col font-sans antialiased selection:bg-[#1B7D3A]/20">
      <Navigation />
      <main className="flex-1 mx-auto w-full max-w-7xl px-4 sm:px-6 lg:px-8 py-6 sm:py-8">
        {children}
      </main>
      <footer className="border-t border-[#E5E7EB] py-5 text-center text-xs text-[#4B5563] bg-white mt-auto">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 flex flex-col sm:flex-row items-center justify-between gap-3">
          <div className="flex items-center gap-2">
            <span className="font-semibold text-black">RasaCare Clinical Intelligence</span>
            <span className="text-[#9CA3AF]">•</span>
            <span className="text-[#4B5563]">Administrative Console</span>
          </div>
          <div className="flex items-center gap-3 text-[11px] text-[#4B5563]">
            <span className="inline-flex items-center gap-1.5 font-medium text-[#1B7D3A]">
              <span className="w-1.5 h-1.5 rounded-full bg-[#1B7D3A] animate-pulse" />
              PHI & HIPAA Secure
            </span>
            <span className="text-[#9CA3AF]">•</span>
            <span>RasaCare Engine v1.2</span>
          </div>
        </div>
      </footer>
    </div>
  );
}
