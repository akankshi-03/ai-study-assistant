"use client";

import { useEffect, useMemo, useRef, useState } from "react";
import { Loader2, MessageSquareText, SendHorizonal } from "lucide-react";

import { apiClient } from "@/lib/api";
import { formatDate } from "@/lib/utils";
import { useAppStore } from "@/stores/app-store";
import type { ChatMessage, ChatSession, Document } from "@/types/api";
import { Avatar } from "@/components/ui/avatar";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";

export function ChatPanel({
  documents,
  initialDocumentId
}: {
  documents: Document[];
  initialDocumentId?: string;
}) {
  const [selectedDocumentId, setSelectedDocumentId] = useState(
    initialDocumentId ?? documents[0]?.id ?? ""
  );

  const [session, setSession] = useState<ChatSession | null>(null);
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [draft, setDraft] = useState("");
  const [loading, setLoading] = useState(false);
  const [sending, setSending] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const startedAtRef = useRef<string>(new Date().toISOString());

  const setActiveDocumentId = useAppStore(
    (state) => state.setActiveDocumentId
  );

  const setActiveChatSessionId = useAppStore(
    (state) => state.setActiveChatSessionId
  );

  const selectedDocument = useMemo(
    () =>
      documents.find(
        (document) => document.id === selectedDocumentId
      ) ?? null,
    [documents, selectedDocumentId]
  );

  useEffect(() => {
    if (!selectedDocumentId && documents[0]) {
      setSelectedDocumentId(
        initialDocumentId ?? documents[0].id
      );
    }
  }, [documents, initialDocumentId, selectedDocumentId]);

  useEffect(() => {
    setActiveDocumentId(selectedDocumentId || null);
  }, [selectedDocumentId, setActiveDocumentId]);

  useEffect(() => {
    if (!selectedDocumentId) return;

    let cancelled = false;

    const bootstrapSession = async () => {
      setLoading(true);
      setError(null);
      setMessages([]);
      setSession(null);

      try {
        const nextSession =
          await apiClient.createChatSession(
            selectedDocumentId,
            selectedDocument?.title
          );

        if (cancelled) return;

        setSession(nextSession);
        setActiveChatSessionId(nextSession.id);

        const result =
          await apiClient.fetchChatMessages(
            nextSession.id
          );

        if (!cancelled) {
          setMessages(result.messages);
        }
      } catch {
        if (!cancelled) {
          setError(
            "Unable to start a chat session for this document."
          );
        }
      } finally {
        if (!cancelled) {
          setLoading(false);
        }
      }
    };

    void bootstrapSession();

    return () => {
      cancelled = true;
    };
  }, [
    selectedDocumentId,
    selectedDocument?.title,
    setActiveChatSessionId
  ]);

  /* FIXED: only fetch once when session changes */
  useEffect(() => {
    if (!session) return;

    void apiClient
      .fetchChatMessages(session.id)
      .then((result) => {
        setMessages(result.messages);
      })
      .catch(() => {});
  }, [session]);

  const handleSend = async () => {
    if (!session || !draft.trim() || sending) return;

    setSending(true);
    setError(null);

    const content = draft.trim();
    setDraft("");

    try {
      const response =
        await apiClient.sendChatMessage(
          session.id,
          content
        );

      setSession(response.session);

      setMessages((current) => [
        ...current,
        response.user_message,
        response.assistant_message
      ]);

      try {
        await apiClient.createStudySession({
          document_id: session.document_id,
          chat_session_id: session.id,
          activity_type: "chat",
          started_at: startedAtRef.current,
          ended_at: new Date().toISOString(),
          metadata: {
            turn_count: messages.length + 2
          }
        });
      } catch {
        /* ignore progress log error */
      }

      startedAtRef.current =
        new Date().toISOString();
    } catch {
      setError(
        "The assistant could not answer that message."
      );
    } finally {
      setSending(false);
    }
  };

  return (
    <div className="grid gap-6 xl:grid-cols-[320px_minmax(0,1fr)]">
      <Card>
        <CardHeader>
          <CardTitle>Choose a document</CardTitle>
          <CardDescription>
            Each chat session stays grounded in one indexed PDF.
          </CardDescription>
        </CardHeader>

        <CardContent className="space-y-3">
          {documents.length === 0 ? (
            <div className="rounded-2xl border border-dashed border-border p-4 text-sm text-muted-foreground">
              No ready documents available yet.
            </div>
          ) : null}

          {documents.map((document) => (
            <button
              key={document.id}
              type="button"
              onClick={() =>
                setSelectedDocumentId(document.id)
              }
              className={`w-full rounded-2xl border p-4 text-left transition-colors ${
                document.id === selectedDocumentId
                  ? "border-primary bg-primary/5"
                  : "border-border bg-white hover:bg-muted/50"
              }`}
            >
              <p className="font-semibold">
                {document.title}
              </p>

              <p className="mt-1 text-sm text-muted-foreground">
                {document.original_filename}
              </p>
            </button>
          ))}
        </CardContent>
      </Card>

      <Card className="flex min-h-[70vh] flex-col">
        <CardHeader className="border-b border-border/70">
          <CardTitle>
            {selectedDocument?.title ??
              "Study chat"}
          </CardTitle>

          <CardDescription>
            Ask grounded questions and cite source chunks automatically.
          </CardDescription>
        </CardHeader>

        <CardContent className="flex flex-1 flex-col gap-4 p-0">
          <div className="flex-1 space-y-4 overflow-y-auto px-6 py-6">
            {loading ? (
              <div className="flex h-full items-center justify-center text-muted-foreground">
                <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                Starting chat session...
              </div>
            ) : null}

            {!loading &&
            messages.length === 0 ? (
              <div className="flex h-full flex-col items-center justify-center rounded-3xl border border-dashed border-border bg-muted/40 px-6 py-12 text-center">
                <MessageSquareText className="mb-4 h-8 w-8 text-primary" />

                <p className="font-semibold">
                  No messages yet
                </p>

                <p className="mt-2 max-w-md text-sm text-muted-foreground">
                  Ask for explanations,
                  definitions, comparisons, or
                  targeted study help based on
                  the selected document.
                </p>
              </div>
            ) : null}

            {messages.map((message) => (
              <div
                key={message.id}
                className={`flex gap-3 ${
                  message.role === "user"
                    ? "justify-end"
                    : "justify-start"
                }`}
              >
                {message.role !== "user" ? (
                  <Avatar label="AI" />
                ) : null}

                <div
                  className={`max-w-3xl rounded-3xl px-4 py-3 ${
                    message.role === "user"
                      ? "bg-primary text-primary-foreground"
                      : "border border-border bg-white"
                  }`}
                >
                  <p className="whitespace-pre-wrap text-sm leading-6">
                    {message.content}
                  </p>

                  {message.sources.length >
                  0 ? (
                    <div className="mt-3 space-y-2 rounded-2xl bg-muted/60 p-3 text-xs text-muted-foreground">
                      {message.sources.map(
                        (source) => (
                          <div
                            key={
                              source.chunk_id
                            }
                          >
                            <p className="font-semibold text-foreground">
                              {
                                source.document_title
                              }{" "}
                              - page{" "}
                              {source.page_number ??
                                "?"}
                            </p>

                            <p className="line-clamp-2">
                              {
                                source.content
                              }
                            </p>
                          </div>
                        )
                      )}
                    </div>
                  ) : null}

                  <p className="mt-2 text-xs opacity-70">
                    {formatDate(
                      message.created_at
                    )}
                  </p>
                </div>

                {message.role === "user" ? (
                  <Avatar
                    label="You"
                    tone="secondary"
                  />
                ) : null}
              </div>
            ))}
          </div>

          <div className="border-t border-border/70 px-6 py-4">
            <div className="flex gap-3">
              <Input
                value={draft}
                placeholder="Ask something grounded in the selected document..."
                onChange={(event) =>
                  setDraft(
                    event.target.value
                  )
                }
                onKeyDown={(event) => {
                  if (
                    event.key === "Enter"
                  ) {
                    event.preventDefault();
                    void handleSend();
                  }
                }}
              />

              <Button
                disabled={
                  !draft.trim() ||
                  sending ||
                  !session
                }
                onClick={() =>
                  void handleSend()
                }
              >
                {sending ? (
                  <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                ) : (
                  <SendHorizonal className="mr-2 h-4 w-4" />
                )}
                Send
              </Button>
            </div>

            {error ? (
              <p className="mt-2 text-sm text-rose-700">
                {error}
              </p>
            ) : null}
          </div>
        </CardContent>
      </Card>
    </div>
  );
}