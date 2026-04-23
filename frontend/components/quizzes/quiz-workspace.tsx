"use client";

import { useEffect, useMemo, useState } from "react";
import { Brain, CheckCircle2, Loader2 } from "lucide-react";

import { apiClient } from "@/lib/api";
import { formatDate } from "@/lib/utils";
import type { Document, Quiz, QuizAttempt } from "@/types/api";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";

export function QuizWorkspace({
  documents,
  initialDocumentId
}: {
  documents: Document[];
  initialDocumentId?: string;
}) {
  const [quizzes, setQuizzes] = useState<Quiz[]>([]);
  const [selectedQuizId, setSelectedQuizId] = useState<string | null>(null);
  const [attempts, setAttempts] = useState<QuizAttempt[]>([]);
  const [answers, setAnswers] = useState<Record<string, string>>({});
  const [difficulty, setDifficulty] = useState<"easy" | "medium" | "hard">("medium");
  const [questionCount, setQuestionCount] = useState(5);
  const [documentId, setDocumentId] = useState(initialDocumentId ?? documents[0]?.id ?? "");
  const [generating, setGenerating] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [lastAttempt, setLastAttempt] = useState<QuizAttempt | null>(null);

  const selectedQuiz = useMemo(
    () => quizzes.find((quiz) => quiz.id === selectedQuizId) ?? null,
    [quizzes, selectedQuizId]
  );

  useEffect(() => {
    if (!documentId && documents[0]) {
      setDocumentId(initialDocumentId ?? documents[0].id);
    }
  }, [documentId, documents, initialDocumentId]);

  useEffect(() => {
    const load = async () => {
      setLoading(true);
      try {
        const quizList = await apiClient.fetchQuizzes();
        setQuizzes(quizList);
        if (quizList[0]) {
          setSelectedQuizId(quizList[0].id);
        }
      } finally {
        setLoading(false);
      }
    };

    void load();
  }, []);

  useEffect(() => {
    if (!selectedQuizId) {
      setAttempts([]);
      return;
    }

    void apiClient.fetchQuizAttempts(selectedQuizId).then(setAttempts).catch(() => setAttempts([]));
  }, [selectedQuizId]);

  const handleGenerateQuiz = async () => {
    if (!documentId) {
      return;
    }

    setGenerating(true);
    setError(null);
    try {
      const response = await apiClient.generateQuiz({
        document_id: documentId,
        difficulty,
        question_count: questionCount
      });
      const nextQuizzes = [response.quiz, ...quizzes];
      setQuizzes(nextQuizzes);
      setSelectedQuizId(response.quiz.id);
      setAnswers({});
      setLastAttempt(null);
    } catch {
      setError("Quiz generation failed. Ensure the document is indexed and ready.");
    } finally {
      setGenerating(false);
    }
  };

  const handleSubmit = async () => {
    if (!selectedQuiz) {
      return;
    }

    setSubmitting(true);
    setError(null);
    try {
      const attempt = await apiClient.submitQuizAttempt(selectedQuiz.id, {
        started_at: new Date().toISOString(),
        answers: Object.entries(answers).map(([question_id, selected_option_key]) => ({
          question_id,
          selected_option_key
        }))
      });
      setLastAttempt(attempt);
      setAttempts((current) => [attempt, ...current]);
    } catch {
      setError("Quiz submission failed. Make sure each answer maps to a valid question.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="grid gap-6 xl:grid-cols-[340px_minmax(0,1fr)]">
      <div className="space-y-6">
        <Card>
          <CardHeader>
            <CardTitle>Generate a quiz</CardTitle>
            <CardDescription>Create grounded MCQs from any indexed document.</CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            <select
              className="h-11 w-full rounded-xl border border-input bg-white px-3 text-sm"
              onChange={(event) => setDocumentId(event.target.value)}
              value={documentId}
            >
              {documents.map((document) => (
                <option key={document.id} value={document.id}>
                  {document.title}
                </option>
              ))}
            </select>
            <div className="grid grid-cols-2 gap-3">
              <select
                className="h-11 rounded-xl border border-input bg-white px-3 text-sm"
                onChange={(event) => setDifficulty(event.target.value as "easy" | "medium" | "hard")}
                value={difficulty}
              >
                <option value="easy">Easy</option>
                <option value="medium">Medium</option>
                <option value="hard">Hard</option>
              </select>
              <Input
                max={20}
                min={1}
                onChange={(event) => setQuestionCount(Number(event.target.value))}
                type="number"
                value={questionCount}
              />
            </div>
            <Button className="w-full" disabled={generating || !documentId} onClick={() => void handleGenerateQuiz()}>
              {generating ? <Loader2 className="mr-2 h-4 w-4 animate-spin" /> : <Brain className="mr-2 h-4 w-4" />}
              {generating ? "Generating..." : "Generate quiz"}
            </Button>
            {error ? <p className="text-sm text-rose-700">{error}</p> : null}
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Generated quizzes</CardTitle>
          </CardHeader>
          <CardContent className="space-y-3">
            {loading ? <p className="text-sm text-muted-foreground">Loading quizzes...</p> : null}
            {quizzes.map((quiz) => (
              <button
                className={`w-full rounded-2xl border p-4 text-left ${
                  quiz.id === selectedQuizId ? "border-primary bg-primary/5" : "border-border bg-white"
                }`}
                key={quiz.id}
                onClick={() => {
                  setSelectedQuizId(quiz.id);
                  setAnswers({});
                  setLastAttempt(null);
                }}
                type="button"
              >
                <div className="flex items-center justify-between gap-3">
                  <p className="font-semibold">{quiz.title}</p>
                  <Badge variant="outline">{quiz.difficulty}</Badge>
                </div>
                <p className="mt-1 text-sm text-muted-foreground">
                  {quiz.question_count} questions - {formatDate(quiz.created_at)}
                </p>
              </button>
            ))}
          </CardContent>
        </Card>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>{selectedQuiz?.title ?? "Select a quiz"}</CardTitle>
          <CardDescription>Answer each MCQ and submit for an immediate scored attempt.</CardDescription>
        </CardHeader>
        <CardContent className="space-y-6">
          {!selectedQuiz ? (
            <div className="rounded-2xl border border-dashed border-border p-10 text-center text-muted-foreground">
              Generate or select a quiz to start.
            </div>
          ) : (
            <>
              <div className="space-y-5">
                {selectedQuiz.questions.map((question, index) => (
                  <div className="rounded-3xl border border-border/70 bg-white p-5" key={question.question_id}>
                    <p className="font-semibold">
                      {index + 1}. {question.prompt}
                    </p>
                    <div className="mt-4 space-y-3">
                      {question.options.map((option) => (
                        <label
                          className="flex cursor-pointer items-center gap-3 rounded-2xl border border-border px-4 py-3 text-sm hover:bg-muted/50"
                          key={option.key}
                        >
                          <input
                            checked={answers[question.question_id] === option.key}
                            className="h-4 w-4 accent-[hsl(var(--primary))]"
                            name={question.question_id}
                            onChange={() =>
                              setAnswers((current) => ({
                                ...current,
                                [question.question_id]: option.key
                              }))
                            }
                            type="radio"
                          />
                          <span className="font-medium">{option.key}.</span>
                          <span>{option.text}</span>
                        </label>
                      ))}
                    </div>
                  </div>
                ))}
              </div>

              <Button
                className="w-full"
                disabled={submitting || Object.keys(answers).length === 0}
                onClick={() => void handleSubmit()}
              >
                {submitting ? <Loader2 className="mr-2 h-4 w-4 animate-spin" /> : <CheckCircle2 className="mr-2 h-4 w-4" />}
                Submit answers
              </Button>

              {lastAttempt ? (
                <div className="rounded-3xl border border-emerald-200 bg-emerald-50 p-5">
                  <p className="text-lg font-semibold text-emerald-800">
                    Score: {lastAttempt.score}% ({lastAttempt.correct_answers}/{lastAttempt.total_questions})
                  </p>
                  <div className="mt-4 space-y-3 text-sm text-emerald-900">
                    {lastAttempt.results.map((result) => (
                      <div className="rounded-2xl bg-white/80 p-3" key={result.question_id}>
                        <p className="font-medium">
                          {result.is_correct ? "Correct" : "Needs review"} - Selected {result.selected_option_key}, correct{" "}
                          {result.correct_option_key}
                        </p>
                        <p className="mt-1 text-muted-foreground">{result.explanation}</p>
                      </div>
                    ))}
                  </div>
                </div>
              ) : null}

              {attempts.length > 0 ? (
                <div className="rounded-3xl border border-border/70 bg-muted/30 p-5">
                  <p className="font-semibold">Recent attempts</p>
                  <div className="mt-3 space-y-2 text-sm text-muted-foreground">
                    {attempts.slice(0, 5).map((attempt) => (
                      <p key={attempt.id}>
                        {formatDate(attempt.completed_at)} - {attempt.score}% - {attempt.correct_answers}/
                        {attempt.total_questions}
                      </p>
                    ))}
                  </div>
                </div>
              ) : null}
            </>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
