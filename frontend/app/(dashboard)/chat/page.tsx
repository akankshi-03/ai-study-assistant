"use client";

import { useEffect, useState } from "react";
import { useSearchParams } from "next/navigation";

import { apiClient } from "@/lib/api";
import type { Document } from "@/types/api";
import { ChatPanel } from "@/components/chat/chat-panel";

export default function ChatPage() {
  const [documents, setDocuments] = useState<Document[]>([]);
  const searchParams = useSearchParams();
  const initialDocumentId = searchParams.get("documentId") ?? undefined;

  useEffect(() => {
    void apiClient.fetchDocuments().then((allDocuments) => {
      setDocuments(allDocuments.filter((document) => document.status === "ready"));
    });
  }, []);

  return <ChatPanel documents={documents} initialDocumentId={initialDocumentId} />;
}
