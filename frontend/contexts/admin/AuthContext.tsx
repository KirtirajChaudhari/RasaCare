'use client';

import React, { createContext, useContext, useEffect, useState } from 'react';
import { User, Session } from '@supabase/supabase-js';
import { supabase, ADMIN_EMAIL } from '@/lib/admin/supabase';
import { setAuthToken, clearAuthToken } from '@/lib/admin/api';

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

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [session, setSession] = useState<Session | null>(null);
  const [loading, setLoading] = useState(true);
  const [isAdmin, setIsAdmin] = useState(false);

  useEffect(() => {
    // Check if already logged in
    supabase.auth.getSession().then(({ data: { session } }) => {
      setSession(session);
      setUser(session?.user || null);
      const userIsAdmin = session?.user?.email === ADMIN_EMAIL;
      setIsAdmin(userIsAdmin);

      if (session?.access_token) {
        setAuthToken(session.access_token);
      }
      setLoading(false);
    });

    // Listen for auth changes
    const {
      data: { subscription },
    } = supabase.auth.onAuthStateChange((_event, session) => {
      setSession(session);
      setUser(session?.user || null);
      const userIsAdmin = session?.user?.email === ADMIN_EMAIL;
      setIsAdmin(userIsAdmin);

      if (session?.access_token) {
        setAuthToken(session.access_token);
      } else {
        clearAuthToken();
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

      if (data.session?.access_token) {
        setAuthToken(data.session.access_token);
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
