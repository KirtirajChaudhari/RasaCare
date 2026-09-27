'use client';

import React, { createContext, useContext, useEffect, useState } from 'react';
import { User, Session } from '@supabase/supabase-js';
import { supabase, ADMIN_EMAIL } from '@/lib/admin/supabase';
import { setAuthToken, clearAuthToken, exchangeSupabaseToken } from '@/lib/admin/api';

interface AuthContextType {
  user: User | null;
  session: Session | null;
  loading: boolean;
  isAdmin: boolean;
  login: (email: string, password: string) => Promise<{ error?: any }>;
  signInWithGitHub: () => Promise<{ error?: any }>;
  logout: () => Promise<void>;
}

const AuthContext = createContext<AuthContextType>({
  user: null,
  session: null,
  loading: true,
  isAdmin: false,
  login: async () => ({ error: null }),
  signInWithGitHub: async () => ({ error: null }),
  logout: async () => {},
});

export const useAuth = () => useContext(AuthContext);

/**
 * Exchange the Supabase access token for a backend JWT and store it.
 * The backend's /auth/login/supabase endpoint verifies the Supabase JWT,
 * upserts the user with role=ADMIN, then issues a RasaCare backend JWT
 * that deps.get_current_user / deps.require_admin can validate.
 */
async function exchangeAndStoreToken(supabaseToken: string): Promise<void> {
  try {
    const backendJwt = await exchangeSupabaseToken(supabaseToken, 'ADMIN');
    setAuthToken(backendJwt);
    // Persist so the token survives page refreshes within the session
    if (typeof window !== 'undefined') {
      sessionStorage.setItem('rcAdminBackendToken', backendJwt);
    }
  } catch (err) {
    console.warn('[Admin] Token exchange failed:', err);
    // Clear stale token so subsequent requests fail cleanly rather than with a stale 403
    clearAuthToken();
    if (typeof window !== 'undefined') {
      sessionStorage.removeItem('rcAdminBackendToken');
    }
  }
}

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [session, setSession] = useState<Session | null>(null);
  const [loading, setLoading] = useState(true);
  const [isAdmin, setIsAdmin] = useState(false);

  useEffect(() => {
    // Restore persisted backend token from sessionStorage on mount
    if (typeof window !== 'undefined') {
      const saved = sessionStorage.getItem('rcAdminBackendToken');
      if (saved) setAuthToken(saved);
    }

    // Check if already logged in
    supabase.auth.getSession().then(async ({ data: { session } }) => {
      setSession(session);
      setUser(session?.user || null);
      const userIsAdmin = session?.user?.email === ADMIN_EMAIL;
      setIsAdmin(userIsAdmin);

      if (session?.access_token && userIsAdmin) {
        // Always re-exchange on mount to get a fresh backend token
        await exchangeAndStoreToken(session.access_token);
      }
      setLoading(false);
    });

    // Listen for auth changes
    const {
      data: { subscription },
    } = supabase.auth.onAuthStateChange(async (_event, session) => {
      setSession(session);
      setUser(session?.user || null);
      const userIsAdmin = session?.user?.email === ADMIN_EMAIL;
      setIsAdmin(userIsAdmin);

      if (session?.access_token && userIsAdmin) {
        await exchangeAndStoreToken(session.access_token);
      } else {
        clearAuthToken();
        if (typeof window !== 'undefined') {
          sessionStorage.removeItem('rcAdminBackendToken');
        }
      }
      setLoading(false);
    });

    return () => subscription.unsubscribe();
  }, []);

  const login = async (email: string, password: string) => {
    try {
      // Verify admin email
      if (email !== ADMIN_EMAIL) {
        return { error: { message: 'Access restricted to admin account only' } };
      }

      const { data, error } = await supabase.auth.signInWithPassword({
        email,
        password,
      });

      if (error) {
        return { error };
      }

      // Exchange Supabase token for backend JWT
      if (data.session?.access_token) {
        await exchangeAndStoreToken(data.session.access_token);
      }

      return { error: null };
    } catch (error) {
      return { error };
    }
  };

  const signInWithGitHub = async () => {
    try {
      const siteUrl =
        process.env.NEXT_PUBLIC_SITE_URL ||
        (typeof window !== 'undefined' ? window.location.origin : 'http://localhost:3000');

      const { error } = await supabase.auth.signInWithOAuth({
        provider: 'github',
        options: {
          redirectTo: `${siteUrl}/auth/callback`,
        },
      });
      return { error };
    } catch (error) {
      return { error };
    }
  };

  const logout = async () => {
    await supabase.auth.signOut();
    clearAuthToken();
    if (typeof window !== 'undefined') {
      sessionStorage.removeItem('rcAdminBackendToken');
    }
    setUser(null);
    setSession(null);
    setIsAdmin(false);
  };

  return (
    <AuthContext.Provider
      value={{
        user,
        session,
        loading,
        isAdmin,
        login,
        signInWithGitHub,
        logout,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}
