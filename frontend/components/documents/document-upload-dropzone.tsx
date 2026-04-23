"use client";

import { useRef, useState } from "react";
import { FileUp, Loader2 } from "lucide-react";

import { apiClient } from "@/lib/api";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";

export function DocumentUploadDropzone({ onUploaded }: { onUploaded: () => void }) {
  const [dragActive, setDragActive] = useState(false);
  const [title, setTitle] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const fileInputRef = useRef<HTMLInputElement | null>(null);

  const handleFile = async (file: File | null) => {
    if (!file) {
      return;
    }

    setSubmitting(true);
    setError(null);

    try {
      await apiClient.uploadDocument(file, title.trim() || undefined);
      setTitle("");
      onUploaded();
    } catch (uploadError) {
      setError("Upload failed. Check that the file is a valid PDF and try again.");
    } finally {
      setSubmitting(false);
      if (fileInputRef.current) {
        fileInputRef.current.value = "";
      }
    }
  };

  return (
    <Card className="border-dashed border-primary/30 bg-gradient-to-br from-white to-amber-50/80">
      <CardHeader>
        <CardTitle>Upload a study document</CardTitle>
        <CardDescription>
          Drag in a PDF to start chunking, embedding, and AI-ready indexing.
        </CardDescription>
      </CardHeader>
      <CardContent className="space-y-4">
        <Input onChange={(event) => setTitle(event.target.value)} placeholder="Optional custom title" value={title} />
        <div
          className={`rounded-3xl border-2 border-dashed p-10 text-center transition-colors ${
            dragActive ? "border-primary bg-primary/5" : "border-border bg-white/80"
          }`}
          onDragOver={(event) => {
            event.preventDefault();
            setDragActive(true);
          }}
          onDragLeave={() => setDragActive(false)}
          onDrop={(event) => {
            event.preventDefault();
            setDragActive(false);
            handleFile(event.dataTransfer.files?.[0] ?? null);
          }}
        >
          <FileUp className="mx-auto mb-4 h-10 w-10 text-primary" />
          <p className="font-medium text-foreground">Drop a PDF here or browse from your device</p>
          <p className="mt-2 text-sm text-muted-foreground">Maximum file size depends on your backend upload limit.</p>
          <input
            accept=".pdf,application/pdf"
            className="hidden"
            onChange={(event) => handleFile(event.target.files?.[0] ?? null)}
            ref={fileInputRef}
            type="file"
          />
          <Button
            className="mt-6"
            disabled={submitting}
            onClick={() => fileInputRef.current?.click()}
            type="button"
          >
            {submitting ? <Loader2 className="mr-2 h-4 w-4 animate-spin" /> : null}
            {submitting ? "Uploading..." : "Choose PDF"}
          </Button>
        </div>
        {error ? <p className="text-sm text-rose-700">{error}</p> : null}
      </CardContent>
    </Card>
  );
}
