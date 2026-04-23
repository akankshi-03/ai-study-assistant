import { Badge } from "@/components/ui/badge";
import type { DocumentStatus } from "@/types/api";

export function DocumentStatusBadge({ status }: { status: DocumentStatus }) {
  if (status === "ready") {
    return <Badge variant="success">Ready</Badge>;
  }
  if (status === "processing") {
    return <Badge variant="warning">Processing</Badge>;
  }
  if (status === "failed") {
    return <Badge variant="destructive">Failed</Badge>;
  }
  return <Badge variant="outline">Uploaded</Badge>;
}
