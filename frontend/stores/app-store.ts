"use client";

import { create } from "zustand";

interface AppState {
  activeDocumentId: string | null;
  activeChatSessionId: string | null;
  setActiveDocumentId: (activeDocumentId: string | null) => void;
  setActiveChatSessionId: (activeChatSessionId: string | null) => void;
}

export const useAppStore = create<AppState>((set) => ({
  activeDocumentId: null,
  activeChatSessionId: null,
  setActiveDocumentId: (activeDocumentId) => set({ activeDocumentId }),
  setActiveChatSessionId: (activeChatSessionId) => set({ activeChatSessionId })
}));
