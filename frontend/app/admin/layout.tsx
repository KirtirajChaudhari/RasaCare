import type { Metadata } from 'next';
import { AuthProvider } from '@/contexts/admin/AuthContext';
import { ProtectedRoute } from './protected-route';
import { AdminShell } from './admin-shell';
import './globals.css';

export const metadata: Metadata = {
  title: 'RasaCare Admin Portal | Clinical Intelligence',
  description: 'Clinical administrative dashboard and telemetry for RasaCare',
};

export default function AdminLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <AuthProvider>
      <ProtectedRoute>
        <AdminShell>{children}</AdminShell>
      </ProtectedRoute>
    </AuthProvider>
  );
}
