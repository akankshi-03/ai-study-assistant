export type DocumentStatus = "uploaded" | "processing" | "ready" | "failed";
export type ChatRole = "system" | "user" | "assistant";
export type SummaryFormat = "brief" | "detailed" | "bullet";
export type StudySessionType = "reading" | "chat" | "quiz" | "summary" | "review";

export interface Document {
  id: string;
  title: string;
  original_filename: string;
  status: DocumentStatus;
  storage_path: string;
  mime_type: string;
  file_size: number;
  page_count: number | null;
  processing_error: string | null;
  metadata_json: Record<string, unknown>;
  created_at: string;
  updated_at: string;
}

export interface SourceReference {
  chunk_id: string;
  document_id: string;
  document_title: string;
  page_number: number | null;
  chunk_index: number;
  similarity_score?: number | null;
  content: string;
}

export interface ChatSession {
  id: string;
  document_id: string | null;
  title: string | null;
  created_at: string;
  last_message_at: string | null;
}

export interface ChatMessage {
  id: string;
  role: ChatRole;
  content: string;
  created_at: string;
  sources: SourceReference[];
}

export interface QuizQuestionOption {
  key: string;
  text: string;
}

export interface QuizQuestion {
  question_id: string;
  prompt: string;
  options: QuizQuestionOption[];
  correct_option_key: string;
  explanation: string;
  source_chunk_ids: string[];
}

export interface Quiz {
  id: string;
  document_id: string | null;
  title: string;
  quiz_type: string;
  difficulty: string;
  question_count: number;
  status: "draft" | "generated" | "archived";
  questions: QuizQuestion[];
  created_at: string;
}

export interface QuizAttemptQuestionResult {
  question_id: string;
  selected_option_key: string;
  correct_option_key: string;
  is_correct: boolean;
  explanation: string;
}

export interface QuizAttempt {
  id: string;
  quiz_id: string;
  score: number;
  total_questions: number;
  correct_answers: number;
  started_at: string;
  completed_at: string;
  results: QuizAttemptQuestionResult[];
}

export interface Summary {
  id: string;
  document_id: string;
  title: string;
  format: SummaryFormat;
  content: string;
  version: number;
  created_at: string;
  sources: SourceReference[];
}

export interface StudySession {
  id: string;
  document_id: string | null;
  chat_session_id: string | null;
  activity_type: StudySessionType;
  started_at: string;
  ended_at: string | null;
  duration_seconds: number | null;
  metadata: Record<string, unknown>;
}

export interface ActivityHistoryItem {
  activity_type: string;
  occurred_at: string;
  title: string;
  details: Record<string, unknown>;
}

export interface ProgressOverview {
  total_study_sessions: number;
  total_quiz_attempts: number;
  average_quiz_score: number;
  best_quiz_score: number;
}
