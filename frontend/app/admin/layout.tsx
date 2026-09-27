import type { Metadata } from 'next';
import { AuthProvider } from '@/contexts/admin/AuthContext';
import { Navigation } from '@/components/admin/Navigation';
import { ProtectedRoute } from './protected-route';
import './globals.css';

export const metadata: Metadata = {
  title: 'RasaCare Admin Portal',
  description: 'Clinical admin dashboard for RasaCare',
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en">
      <head>
        <meta charSet="utf-8" />
        <meta name="viewport" content="width=device-width, initial-scale=1" />
      </head>
      <body className="bg-gray-50">
        <AuthProvider>
          <ProtectedRoute>
            <Navigation />
            <main className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8 py-8">
              {children}
            </main>
          </ProtectedRoute>
        </AuthProvider>
      </body>
    </html>
  );
}
