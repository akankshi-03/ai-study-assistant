import Link from "next/link";
import { ArrowRight, FileText } from "lucide-react";

import { formatBytes, formatDate } from "@/lib/utils";
import type { Document } from "@/types/api";
import { DocumentStatusBadge } from "@/components/documents/document-status-badge";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";

export function DocumentList({ documents }: { documents: Document[] }) {
  return (
    <Card>
      <CardHeader>
        <CardTitle>Document library</CardTitle>
      </CardHeader>
      <CardContent>
        <div className="space-y-3">
          {documents.length === 0 ? (
            <div className="rounded-2xl border border-dashed border-border px-4 py-10 text-center text-sm text-muted-foreground">
              No documents uploaded yet.
            </div>
          ) : null}
          {documents.map((document) => (
            <Link
              className="flex items-center justify-between rounded-2xl border border-border/70 bg-white px-4 py-4 transition-colors hover:bg-muted/40"
              href={`/documents/${document.id}`}
              key={document.id}
            >
              <div className="flex min-w-0 items-start gap-4">
                <div className="rounded-2xl bg-secondary p-3 text-secondary-foreground">
                  <FileText className="h-4 w-4" />
                </div>
                <div className="min-w-0">
                  <div className="flex items-center gap-3">
                    <p className="truncate font-semibold text-foreground">{document.title}</p>
                    <DocumentStatusBadge status={document.status} />
                  </div>
                  <p className="mt-1 text-sm text-muted-foreground">{document.original_filename}</p>
                  <p className="mt-1 text-xs text-muted-foreground">
                    {formatBytes(document.file_size)} - {formatDate(document.created_at)}
                  </p>
                </div>
              </div>
              <ArrowRight className="h-4 w-4 shrink-0 text-muted-foreground" />
            </Link>
          ))}
        </div>
      </CardContent>
    </Card>
  );
}
