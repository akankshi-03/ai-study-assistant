"use client";

import { useEffect, useMemo, useState } from "react";

import { apiClient } from "@/lib/api";
import type { Document } from "@/types/api";
import { DocumentList } from "@/components/documents/document-list";
import { DocumentUploadDropzone } from "@/components/documents/document-upload-dropzone";

export default function DocumentsPage() {
  const [documents, setDocuments] = useState<Document[]>([]);

  const loadDocuments = async () => {
    const nextDocuments = await apiClient.fetchDocuments();
    setDocuments(nextDocuments);
  };

  useEffect(() => {
    void loadDocuments();
  }, []);

  useEffect(() => {
    if (!documents.some((document) => document.status === "processing" || document.status === "uploaded")) {
      return;
    }

    const interval = window.setInterval(() => {
      void loadDocuments();
    }, 5000);

    return () => window.clearInterval(interval);
  }, [documents]);

  const stats = useMemo(() => {
    const ready = documents.filter((document) => document.status === "ready").length;
    const processing = documents.filter((document) => document.status === "processing").length;
    const failed = documents.filter((document) => document.status === "failed").length;
    return { ready, processing, failed };
  }, [documents]);

  return (
    <div className="space-y-6">
      <section className="grid gap-4 md:grid-cols-3">
        <StatCard label="Ready documents" value={stats.ready} />
        <StatCard label="Processing" value={stats.processing} />
        <StatCard label="Failed" value={stats.failed} />
      </section>

      <section className="grid gap-6 xl:grid-cols-[420px_minmax(0,1fr)]">
        <DocumentUploadDropzone onUploaded={() => void loadDocuments()} />
        <DocumentList documents={documents} />
      </section>
    </div>
  );
}

function StatCard({ label, value }: { label: string; value: number }) {
  return (
    <div className="rounded-3xl border border-border/70 bg-white p-6 shadow-panel">
      <p className="text-sm text-muted-foreground">{label}</p>
      <p className="mt-2 font-display text-4xl font-semibold">{value}</p>
    </div>
  );
}
