"use client";

import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
} from "react";
import type { Session } from "@supabase/supabase-js";
import { getSupabaseBrowserClient, isSupabaseConfigured } from "@/lib/supabase/client";
import { hashPin, makeSalt, verifyPin } from "@/lib/pin";

export interface Profile {
  id: string;
  display_name: string;
  grade: number;
  parent_email: string;
  pin_hash: string;
  pin_salt: string;
}

export interface SignUpArgs {
  email: string;
  password: string;
  displayName: string;
  grade: number;
  pin: string;
}

interface AuthContextValue {
  loading: boolean;
  configured: boolean;
  session: Session | null;
  profile: Profile | null;
  signUp: (args: SignUpArgs) => Promise<{ error?: string }>;
  signIn: (email: string, password: string) => Promise<{ error?: string }>;
  signOut: () => Promise<void>;
  verifyParentPin: (pin: string) => Promise<boolean>;
}

const AuthContext = createContext<AuthContextValue | null>(null);

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const configured = isSupabaseConfigured();
  const [loading, setLoading] = useState(true);
  const [session, setSession] = useState<Session | null>(null);
  const [profile, setProfile] = useState<Profile | null>(null);

  const loadProfile = useCallback(async (userId: string) => {
    const supabase = getSupabaseBrowserClient();
    if (!supabase) return;
    const { data } = await supabase
      .from("profiles")
      .select("id, display_name, grade, parent_email, pin_hash, pin_salt")
      .eq("id", userId)
      .single();
    setProfile((data as Profile) ?? null);
  }, []);

  useEffect(() => {
    const supabase = getSupabaseBrowserClient();
    if (!supabase) {
      setLoading(false);
      return;
    }

    supabase.auth.getSession().then(({ data }) => {
      setSession(data.session);
      if (data.session?.user) loadProfile(data.session.user.id);
      setLoading(false);
    });

    const {
      data: { subscription },
    } = supabase.auth.onAuthStateChange((_event, newSession) => {
      setSession(newSession);
      if (newSession?.user) loadProfile(newSession.user.id);
      else setProfile(null);
    });

    return () => subscription.unsubscribe();
  }, [loadProfile]);

  const signUp = useCallback(
    async ({ email, password, displayName, grade, pin }: SignUpArgs) => {
      const supabase = getSupabaseBrowserClient();
      if (!supabase) return { error: "Supabase is not configured yet." };

      const { data, error } = await supabase.auth.signUp({ email, password });
      if (error) return { error: error.message };

      const user = data.user;
      if (!user) return { error: "Sign-up did not return a user." };

      const salt = makeSalt();
      const pin_hash = await hashPin(pin, salt);

      const { error: profileError } = await supabase.from("profiles").insert({
        id: user.id,
        display_name: displayName,
        grade,
        parent_email: email,
        pin_hash,
        pin_salt: salt,
      });

      if (profileError) {
        // Most common cause: email confirmation is ON, so there is no session
        // yet and RLS blocks the insert. See webapp README for the fix.
        return {
          error:
            "Account created, but profile could not be saved. Disable email confirmation in Supabase for local dev, then sign in. (" +
            profileError.message +
            ")",
        };
      }

      if (data.session?.user) await loadProfile(data.session.user.id);
      return {};
    },
    [loadProfile],
  );

  const signIn = useCallback(
    async (email: string, password: string) => {
      const supabase = getSupabaseBrowserClient();
      if (!supabase) return { error: "Supabase is not configured yet." };
      const { data, error } = await supabase.auth.signInWithPassword({
        email,
        password,
      });
      if (error) return { error: error.message };
      if (data.session?.user) {
        setSession(data.session);
        await loadProfile(data.session.user.id);
      }
      return {};
    },
    [loadProfile],
  );

  const signOut = useCallback(async () => {
    const supabase = getSupabaseBrowserClient();
    if (!supabase) return;
    await supabase.auth.signOut();
    setProfile(null);
  }, []);

  const verifyParentPin = useCallback(
    async (pin: string) => {
      if (!profile) return false;
      return verifyPin(pin, profile.pin_salt, profile.pin_hash);
    },
    [profile],
  );

  const value = useMemo<AuthContextValue>(
    () => ({
      loading,
      configured,
      session,
      profile,
      signUp,
      signIn,
      signOut,
      verifyParentPin,
    }),
    [loading, configured, session, profile, signUp, signIn, signOut, verifyParentPin],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used within <AuthProvider>");
  return ctx;
}
