import Link from "next/link";
import { Brain, FileClock, MessageSquareText, ScrollText } from "lucide-react";

import { cn, formatBytes, formatDate } from "@/lib/utils";
import type { Document, Summary } from "@/types/api";
import { DocumentStatusBadge } from "@/components/documents/document-status-badge";
import { Button, buttonVariants } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";

export function DocumentDetailOverview({
  document,
  summaries,
  onGenerateSummary
}: {
  document: Document;
  summaries: Summary[];
  onGenerateSummary: (format: Summary["format"]) => Promise<void>;
}) {
  return (
    <div className="grid gap-6 xl:grid-cols-[1.2fr_0.8fr]">
      <Card>
        <CardHeader>
          <div className="flex items-start justify-between gap-4">
            <div>
              <CardTitle>{document.title}</CardTitle>
              <CardDescription>{document.original_filename}</CardDescription>
            </div>
            <DocumentStatusBadge status={document.status} />
          </div>
        </CardHeader>
        <CardContent className="space-y-6">
          <div className="grid gap-4 md:grid-cols-2">
            <div className="rounded-2xl bg-muted/60 p-4">
              <p className="text-xs uppercase tracking-[0.2em] text-muted-foreground">File size</p>
              <p className="mt-2 text-lg font-semibold">{formatBytes(document.file_size)}</p>
            </div>
            <div className="rounded-2xl bg-muted/60 p-4">
              <p className="text-xs uppercase tracking-[0.2em] text-muted-foreground">Indexed pages</p>
              <p className="mt-2 text-lg font-semibold">{document.page_count ?? "Pending"}</p>
            </div>
            <div className="rounded-2xl bg-muted/60 p-4">
              <p className="text-xs uppercase tracking-[0.2em] text-muted-foreground">Uploaded</p>
              <p className="mt-2 text-lg font-semibold">{formatDate(document.created_at)}</p>
            </div>
            <div className="rounded-2xl bg-muted/60 p-4">
              <p className="text-xs uppercase tracking-[0.2em] text-muted-foreground">Chunk count</p>
              <p className="mt-2 text-lg font-semibold">
                {String(document.metadata_json.chunk_count ?? "Pending")}
              </p>
            </div>
          </div>

          {document.processing_error ? (
            <div className="rounded-2xl border border-rose-200 bg-rose-50 p-4 text-sm text-rose-700">
              {document.processing_error}
            </div>
          ) : null}

          <div className="grid gap-3 md:grid-cols-3">
            <Link className={cn(buttonVariants({ className: "justify-start" }))} href={`/chat?documentId=${document.id}`}>
              <MessageSquareText className="mr-2 h-4 w-4" />
              Start chat
            </Link>
            <Link
              className={cn(buttonVariants({ variant: "outline", className: "justify-start" }))}
              href={`/quizzes?documentId=${document.id}`}
            >
              <Brain className="mr-2 h-4 w-4" />
              Generate quiz
            </Link>
            <Link
              className={cn(buttonVariants({ variant: "secondary", className: "justify-start" }))}
              href="/progress"
            >
              <FileClock className="mr-2 h-4 w-4" />
              View progress
            </Link>
          </div>
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>Quick summaries</CardTitle>
          <CardDescription>Generate grounded study notes directly from indexed chunks.</CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="grid gap-2 sm:grid-cols-3">
            <Button onClick={() => onGenerateSummary("brief")} variant="outline">
              Brief
            </Button>
            <Button onClick={() => onGenerateSummary("detailed")} variant="outline">
              Detailed
            </Button>
            <Button onClick={() => onGenerateSummary("bullet")} variant="outline">
              Bullet
            </Button>
          </div>

          <div className="space-y-3">
            {summaries.length === 0 ? (
              <div className="rounded-2xl border border-dashed border-border p-4 text-sm text-muted-foreground">
                No summaries generated for this document yet.
              </div>
            ) : null}

            {summaries.map((summary) => (
              <div className="rounded-2xl border border-border/70 bg-white p-4" key={summary.id}>
                <div className="flex items-center gap-2">
                  <ScrollText className="h-4 w-4 text-primary" />
                  <p className="font-semibold">{summary.title}</p>
                </div>
                <p className="mt-2 text-xs uppercase tracking-[0.2em] text-muted-foreground">
                  {summary.format}
                </p>
                <p className="mt-3 line-clamp-6 text-sm leading-6 text-muted-foreground">{summary.content}</p>
              </div>
            ))}
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
