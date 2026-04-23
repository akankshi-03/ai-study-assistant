"use client";

import { create } from "zustand";

interface AuthState {
  userEmail: string | null;
  loading: boolean;
  setUserEmail: (userEmail: string | null) => void;
  setLoading: (loading: boolean) => void;
}

export const useAuthStore = create<AuthState>((set) => ({
  userEmail: null,
  loading: true,
  setUserEmail: (userEmail) => set({ userEmail }),
  setLoading: (loading) => set({ loading })
}));
