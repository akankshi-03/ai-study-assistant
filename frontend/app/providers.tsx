"use client";

import { useEffect } from "react";
import type { Session } from "@supabase/supabase-js";

import { createSupabaseBrowserClient } from "@/lib/supabase/client";
import { useAuthStore } from "@/stores/auth-store";

export function Providers({ children }: { children: React.ReactNode }) {
  const setUserEmail = useAuthStore((state) => state.setUserEmail);
  const setLoading = useAuthStore((state) => state.setLoading);

  useEffect(() => {
    const supabase = createSupabaseBrowserClient();
    const applySession = (session: Session | null) => {
      setUserEmail(session?.user.email ?? null);
      setLoading(false);
    };

    const {
      data: { subscription }
    } = supabase.auth.onAuthStateChange((_event, session) => {
      applySession(session);
    });

    return () => {
      subscription.unsubscribe();
    };
  }, [setLoading, setUserEmail]);

  return children;
}
