"use client";

import { useEffect, useState } from "react";

import { apiClient } from "@/lib/api";
import type { Document, Summary } from "@/types/api";
import { DocumentDetailOverview } from "@/components/documents/document-detail-overview";

export default function DocumentDetailPage({ params }: { params: { id: string } }) {
  const [document, setDocument] = useState<Document | null>(null);
  const [summaries, setSummaries] = useState<Summary[]>([]);

  const load = async () => {
    const [nextDocument, nextSummaries] = await Promise.all([
      apiClient.fetchDocument(params.id),
      apiClient.fetchSummaries(params.id)
    ]);
    setDocument(nextDocument);
    setSummaries(nextSummaries);
  };

  useEffect(() => {
    void load();
  }, [params.id]);

  if (!document) {
    return <div className="rounded-3xl border border-border/70 bg-white p-10">Loading document...</div>;
  }

  return (
    <DocumentDetailOverview
      document={document}
      summaries={summaries}
      onGenerateSummary={async (format) => {
        await apiClient.generateSummary({ document_id: document.id, format });
        await load();
      }}
    />
  );
}
