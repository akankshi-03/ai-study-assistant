"use client";

import axios from "axios";

import { createSupabaseBrowserClient } from "@/lib/supabase/client";
import type {
  ActivityHistoryItem,
  ChatMessage,
  ChatSession,
  Document,
  ProgressOverview,
  Quiz,
  QuizAttempt,
  SourceReference,
  StudySession,
  Summary,
  SummaryFormat
} from "@/types/api";

export const api = axios.create({
  baseURL: process.env.NEXT_PUBLIC_API_URL,
  timeout: 30000
});

api.interceptors.request.use(async (config) => {
  const supabase = createSupabaseBrowserClient();
  const {
    data: { session }
  } = await supabase.auth.getSession();

  if (session?.access_token) {
    config.headers.Authorization = `Bearer ${session.access_token}`;
  }

  return config;
});

export const apiClient = {
  async fetchDocuments() {
    const { data } = await api.get<{ documents: Document[] }>("/api/v1/documents");
    return data.documents;
  },
  async fetchDocument(documentId: string) {
    const { data } = await api.get<Document>(`/api/v1/documents/${documentId}`);
    return data;
  },
  async uploadDocument(file: File, title?: string) {
    const formData = new FormData();
    formData.append("file", file);
    if (title) {
      formData.append("title", title);
    }

    const { data } = await api.post<Document>("/api/v1/documents/upload", formData, {
      headers: {
        "Content-Type": "multipart/form-data"
      }
    });
    return data;
  },
  async createChatSession(documentId: string, title?: string) {
    const { data } = await api.post<ChatSession>("/api/v1/chat/sessions", { document_id: documentId, title });
    return data;
  },
  async fetchChatMessages(sessionId: string) {
    const { data } = await api.get<{ session: ChatSession; messages: ChatMessage[] }>(
      `/api/v1/chat/sessions/${sessionId}/messages`
    );
    return data;
  },
  async sendChatMessage(sessionId: string, content: string) {
    const { data } = await api.post<{
      session: ChatSession;
      user_message: ChatMessage;
      assistant_message: ChatMessage;
    }>(`/api/v1/chat/sessions/${sessionId}/messages`, { content });
    return data;
  },
  async fetchQuizzes() {
    const { data } = await api.get<{ quizzes: Quiz[] }>("/api/v1/quizzes");
    return data.quizzes;
  },
  async fetchQuiz(quizId: string) {
    const { data } = await api.get<Quiz>(`/api/v1/quizzes/${quizId}`);
    return data;
  },
  async fetchQuizAttempts(quizId: string) {
    const { data } = await api.get<{ attempts: QuizAttempt[] }>(`/api/v1/quizzes/${quizId}/attempts`);
    return data.attempts;
  },
  async generateQuiz(payload: {
    document_id: string;
    title?: string;
    difficulty: "easy" | "medium" | "hard";
    question_count: number;
  }) {
    const { data } = await api.post<{ quiz: Quiz; sources: SourceReference[] }>(
      "/api/v1/quizzes/generate",
      payload
    );
    return data;
  },
  async submitQuizAttempt(
    quizId: string,
    payload: {
      answers: { question_id: string; selected_option_key: string }[];
      started_at: string;
    }
  ) {
    const { data } = await api.post<QuizAttempt>(`/api/v1/quizzes/${quizId}/attempts`, payload);
    return data;
  },
  async generateSummary(payload: {
    document_id: string;
    title?: string;
    format: SummaryFormat;
  }) {
    const { data } = await api.post<Summary>("/api/v1/summaries/generate", payload);
    return data;
  },
  async fetchSummaries(documentId?: string) {
    const { data } = await api.get<{ summaries: Summary[] }>("/api/v1/summaries", {
      params: documentId ? { document_id: documentId } : undefined
    });
    return data.summaries;
  },
  async fetchProgressOverview() {
    const { data } = await api.get<ProgressOverview>("/api/v1/progress/overview");
    return data;
  },
  async fetchActivityHistory() {
    const { data } = await api.get<{ items: ActivityHistoryItem[] }>("/api/v1/progress/activity-history");
    return data.items;
  },
  async createStudySession(payload: {
    document_id?: string | null;
    chat_session_id?: string | null;
    activity_type: StudySession["activity_type"];
    started_at: string;
    ended_at?: string | null;
    duration_seconds?: number | null;
    metadata?: Record<string, unknown>;
  }) {
    const { data } = await api.post<StudySession>("/api/v1/progress/study-sessions", payload);
    return data;
  }
};
