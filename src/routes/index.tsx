import { useEffect, useRef, useState, type FormEvent } from "react";
import { createFileRoute } from "@tanstack/react-router";
import {
  Activity,
  Bot,
  Check,
  Clipboard,
  Copy,
  Database,
  Download,
  FileText,
  Gauge,
  Layers3,
  Loader2,
  Plus,
  Search,
  ScanSearch,
  Trash2,
  Upload,
  X,
  type LucideIcon,
} from "lucide-react";

import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
} from "@/components/ui/alert-dialog";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Switch } from "@/components/ui/switch";
import { API_BASE_URL, apiUrl } from "@/lib/api";

export const Route = createFileRoute("/")({
  head: () => ({
    meta: [
      { title: "IndexForge — Intelligent RAG Infrastructure" },
      {
        name: "description",
        content: "A developer dashboard for IndexForge retrieval infrastructure.",
      },
      { property: "og:title", content: "IndexForge — Intelligent RAG Infrastructure" },
      {
        property: "og:description",
        content: "A developer dashboard for IndexForge retrieval infrastructure.",
      },
      { property: "og:type", content: "website" },
      { name: "twitter:card", content: "summary_large_image" },
    ],
  }),
  component: Dashboard,
});

type DashboardView = "Overview" | "Documents" | "Search" | "Ask IndexForge" | "Retrieval Inspector" | "Evaluation";

const navigation: { label: DashboardView; icon: LucideIcon }[] = [
  { label: "Overview", icon: Activity },
  { label: "Documents", icon: FileText },
  { label: "Search", icon: Search },
  { label: "Retrieval Inspector", icon: ScanSearch },
  { label: "Evaluation", icon: Gauge },
  { label: "Ask IndexForge", icon: Bot },
];

type HealthState =
  | { status: "checking" }
  | { status: "ok"; service: string; version: string }
  | { status: "error"; message: string };

function healthBadge(health: HealthState) {
  if (health.status === "ok") {
    return {
      label: "CONNECTED",
      sidebarLabel: "API connected",
      dot: "bg-status-online",
      text: "text-status-online",
      pill: "border-status-online/25 bg-status-online/10 text-status-online",
    };
  }
  if (health.status === "error") {
    return {
      label: "OFFLINE",
      sidebarLabel: "API unreachable",
      dot: "bg-status-offline",
      text: "text-status-offline",
      pill: "border-status-offline/25 bg-status-offline/10 text-status-offline",
    };
  }
  return {
    label: "CHECKING…",
    sidebarLabel: "Checking API…",
    dot: "bg-muted-foreground",
    text: "text-muted-foreground",
    pill: "border-border bg-secondary text-muted-foreground",
  };
}

function Dashboard() {
  const [activeView, setActiveView] = useState<DashboardView>("Overview");
  const [health, setHealth] = useState<HealthState>({ status: "checking" });
  const [copied, setCopied] = useState(false);
  const activeItem = navigation.find((item) => item.label === activeView);
  const badge = healthBadge(health);

  useEffect(() => {
    let cancelled = false;
    const checkHealth = async () => {
      try {
        const response = await fetch(`${API_BASE_URL}/health`);
        if (!response.ok) throw new Error(`HTTP ${response.status}`);
        const data = (await response.json()) as { service?: string; version?: string };
        if (!cancelled) {
          setHealth({
            status: "ok",
            service: data.service ?? "IndexForge",
            version: data.version ?? "",
          });
        }
      } catch (err) {
        if (!cancelled) {
          setHealth({
            status: "error",
            message: err instanceof Error ? err.message : "Request failed",
          });
        }
      }
    };
    void checkHealth();
    const interval = window.setInterval(() => void checkHealth(), 30000);
    return () => {
      cancelled = true;
      window.clearInterval(interval);
    };
  }, []);

  const copyApiUrl = async () => {
    try {
      await navigator.clipboard.writeText(API_BASE_URL);
      setCopied(true);
      window.setTimeout(() => setCopied(false), 1600);
    } catch {
      setCopied(false);
    }
  };

  return (
    <div className="min-h-screen bg-background text-foreground md:flex">
      <aside className="flex w-full flex-col border-b border-sidebar-border bg-sidebar md:min-h-screen md:w-56 md:shrink-0 md:border-b-0 md:border-r">
        <div className="flex min-h-16 items-center gap-3 px-4 md:px-5">
          <div className="flex size-9 shrink-0 items-center justify-center rounded-md border border-primary/25 bg-primary/10 text-primary">
            <Layers3 className="size-5" aria-hidden="true" />
          </div>
          <div className="min-w-0">
            <p className="truncate text-sm font-semibold">IndexForge</p>
            <p className="font-mono text-[10px] text-muted-foreground">RAG INFRASTRUCTURE</p>
          </div>
        </div>

        <nav aria-label="Dashboard" className="flex gap-1 overflow-x-auto px-3 pb-3 md:flex-1 md:flex-col md:overflow-visible md:px-3 md:py-5">
          <p className="hidden px-2 pb-2 font-mono text-[10px] uppercase text-muted-foreground md:block">
            Workspace
          </p>
          {navigation.map(({ label, icon: Icon }) => {
            const isActive = activeView === label;
            return (
              <Button
                key={label}
                type="button"
                variant="ghost"
                aria-current={isActive ? "page" : undefined}
                onClick={() => setActiveView(label)}
                className={`h-9 shrink-0 justify-start px-2.5 text-xs md:w-full ${
                  isActive
                    ? "bg-sidebar-accent text-sidebar-accent-foreground hover:bg-sidebar-accent"
                    : "text-muted-foreground hover:text-foreground"
                }`}
              >
                <Icon className="size-4" aria-hidden="true" />
                <span className="whitespace-nowrap">{label}</span>
              </Button>
            );
          })}
        </nav>

        <div className="hidden border-t border-sidebar-border px-4 py-4 md:block">
          <div className="flex items-center gap-2 text-xs text-muted-foreground">
            <span className={`size-1.5 rounded-full ${badge.dot}`} />
            <span className={badge.text}>{badge.sidebarLabel}</span>
          </div>
          <p className="mt-2 truncate font-mono text-[10px] text-muted-foreground">{API_BASE_URL}</p>
        </div>
      </aside>

      <main className="min-w-0 flex-1">
        <header className="flex min-h-14 items-center justify-between gap-3 border-b border-border px-4 sm:px-6 lg:px-8">
          <div className="flex min-w-0 items-center gap-2 text-xs">
            <span className="shrink-0 text-muted-foreground">IndexForge</span>
            <span className="text-border">/</span>
            <span className="truncate font-medium">{activeView}</span>
          </div>
          <div className={`flex shrink-0 items-center gap-2 rounded-sm border px-2.5 py-1.5 font-mono text-[10px] ${badge.pill}`}>
            <span className={`size-1.5 rounded-full ${badge.dot}`} />
            <span>{badge.label}</span>
          </div>
        </header>

        <div className="mx-auto max-w-6xl px-4 py-7 sm:px-6 sm:py-9 lg:px-8">
          {activeView === "Overview" && <OverviewPage health={health} onCopy={copyApiUrl} copied={copied} />}
          {activeView === "Documents" && <DocumentsPage />}
          {activeView === "Search" && <SearchPage />}
          {activeView === "Ask IndexForge" && <AskPage />}
          {activeView === "Retrieval Inspector" && <InspectorPage />}
          {activeView === "Evaluation" && <EvaluationPage />}
          {activeItem && (
            <p className="mt-10 border-t border-border pt-4 font-mono text-[10px] text-muted-foreground">
              INDEXFORGE <span className="px-1 text-border">/</span> LOCAL FRONTEND
            </p>
          )}
        </div>
      </main>
    </div>
  );
}

function PageHeading({ title, description }: { title: string; description: string }) {
  return (
    <div className="mb-7 border-b border-border pb-6">
      <p className="mb-2 font-mono text-[10px] uppercase text-primary">IndexForge / Console</p>
      <h1 className="text-2xl font-semibold tracking-normal">{title}</h1>
      <p className="mt-2 max-w-2xl text-sm leading-6 text-muted-foreground">{description}</p>
    </div>
  );
}

function SectionHeading({ title, detail }: { title: string; detail?: string | undefined }) {
  return (
    <div className="mb-4 flex flex-wrap items-baseline justify-between gap-x-4 gap-y-1">
      <h2 className="text-sm font-semibold">{title}</h2>
      {detail && <p className="font-mono text-[10px] text-muted-foreground">{detail}</p>}
    </div>
  );
}

function StatusPill({ label, kind = "neutral" }: { label: string; kind?: "offline" | "info" | "neutral" }) {
  const palette = {
    offline: "border-status-offline/25 bg-status-offline/10 text-status-offline",
    info: "border-status-info/25 bg-status-info/10 text-status-info",
    neutral: "border-border bg-secondary text-muted-foreground",
  };

  return (
    <span className={`inline-flex items-center gap-1.5 rounded-sm border px-2 py-1 font-mono text-[10px] ${palette[kind]}`}>
      {kind !== "neutral" && <span className="size-1.5 rounded-full bg-current" />}
      {label}
    </span>
  );
}

function EmptyState({ icon: Icon, title, detail }: { icon: LucideIcon; title: string; detail: string }) {
  return (
    <div className="flex min-h-44 flex-col items-center justify-center px-5 py-8 text-center">
      <div className="mb-3 flex size-10 items-center justify-center rounded-md border border-border bg-background text-muted-foreground">
        <Icon className="size-4" aria-hidden="true" />
      </div>
      <h3 className="text-sm font-medium">{title}</h3>
      <p className="mt-1 max-w-md text-xs leading-5 text-muted-foreground">{detail}</p>
    </div>
  );
}

function OverviewPage({
  health,
  onCopy,
  copied,
}: {
  health: HealthState;
  onCopy: () => void;
  copied: boolean;
}) {
  const [documents, setDocuments] = useState<ApiDocument[] | null>(null);
  const [docsLoading, setDocsLoading] = useState(true);
  const [docsError, setDocsError] = useState("");

  useEffect(() => {
    let cancelled = false;
    const loadDocuments = async () => {
      setDocsLoading(true);
      setDocsError("");
      try {
        const response = await fetch(apiUrl("/api/v1/documents"));
        if (!response.ok) throw new Error(`Request failed with status ${response.status}`);
        const data = (await response.json()) as { documents?: ApiDocument[] };
        if (!cancelled) setDocuments(data.documents ?? []);
      } catch (err) {
        if (!cancelled) {
          setDocsError(err instanceof Error ? err.message : "Failed to load documents.");
        }
      } finally {
        if (!cancelled) setDocsLoading(false);
      }
    };
    void loadDocuments();
    return () => {
      cancelled = true;
    };
  }, []);

  const totalChunks = documents?.reduce((sum, doc) => sum + doc.chunk_count, 0) ?? 0;
  const connectionKind = health.status === "ok" ? "online" : health.status === "error" ? "offline" : "neutral";

  return (
    <>
      <PageHeading title="Overview" description="System status and document collections." />

      <section className="mb-8">
        <SectionHeading title="System status" detail="LIVE" />
        <div className="grid gap-3 sm:grid-cols-3">
          <StatusCell
            label="API connection"
            value={health.status === "ok" ? "Connected" : health.status === "error" ? "Unreachable" : "Checking…"}
            kind={connectionKind}
          />
          <StatusCell
            label="Service health"
            value={
              health.status === "ok"
                ? `${health.service}${health.version ? ` v${health.version}` : ""}`
                : health.status === "error"
                  ? health.message
                  : "—"
            }
            kind={connectionKind}
          />
          <StatusCell
            label="Indexed documents"
            value={docsLoading ? "…" : documents ? String(documents.length) : "—"}
          />
        </div>
      </section>

      <section className="mb-8">
        <SectionHeading title="FastAPI endpoint" detail="ACTIVE CONFIGURATION" />
        <div className="rounded-md border border-border bg-card p-4 sm:p-5">
          <label htmlFor="api-url" className="mb-2 block text-xs font-medium">Base URL</label>
          <div className="flex flex-col gap-2 sm:flex-row">
            <Input
              id="api-url"
              type="url"
              value={API_BASE_URL}
              readOnly
              spellCheck={false}
              className="h-9 min-w-0 bg-background font-mono text-xs"
            />
            <Button type="button" variant="outline" size="sm" onClick={onCopy} className="shrink-0">
              {copied ? <Check aria-hidden="true" /> : <Clipboard aria-hidden="true" />}
              {copied ? "Copied" : "Copy URL"}
            </Button>
          </div>
          <p className="mt-2 text-xs leading-5 text-muted-foreground">
            All dashboard requests are sent to this FastAPI base URL.
          </p>
        </div>
      </section>

      <section>
        <SectionHeading
          title="Document collections"
          detail={documents ? `${documents.length} document${documents.length === 1 ? "" : "s"} · ${totalChunks} chunks` : undefined}
        />
        <div className="rounded-md border border-border bg-card">
          {docsLoading ? (
            <div className="flex min-h-44 items-center justify-center gap-2 text-xs text-muted-foreground">
              <Loader2 className="size-4 animate-spin" aria-hidden="true" /> Loading documents…
            </div>
          ) : docsError ? (
            <div className="px-5 py-8 text-center">
              <p role="alert" className="text-xs text-status-offline">{docsError}</p>
            </div>
          ) : !documents || documents.length === 0 ? (
            <EmptyState
              icon={Database}
              title="No documents uploaded"
              detail="Upload PDF, DOCX or TXT files from the Documents page to start indexing."
            />
          ) : (
            <ul className="divide-y divide-border">
              {documents.map((document) => (
                <li key={document.id} className="flex items-center justify-between gap-3 px-4 py-3">
                  <div className="min-w-0">
                    <p className="truncate text-sm font-medium">{document.filename}</p>
                    <p className="font-mono text-[10px] uppercase text-muted-foreground">{document.file_type}</p>
                  </div>
                  <span className="shrink-0 font-mono text-[10px] text-muted-foreground">
                    {document.chunk_count} chunks
                  </span>
                </li>
              ))}
            </ul>
          )}
        </div>
      </section>
    </>
  );
}

function StatusCell({ label, value, kind = "neutral" }: { label: string; value: string; kind?: "online" | "offline" | "neutral" }) {
  const dotClass = kind === "online" ? "bg-status-online" : kind === "offline" ? "bg-status-offline" : "";
  const textClass = kind === "online" ? "text-status-online" : kind === "offline" ? "text-status-offline" : "text-foreground";
  return (
    <div className="rounded-md border border-border bg-card px-4 py-3.5">
      <p className="text-xs text-muted-foreground">{label}</p>
      <div className="mt-2 flex items-center gap-2">
        {dotClass && <span className={`size-1.5 rounded-full ${dotClass}`} />}
        <p className={`text-sm font-medium ${textClass}`}>
          {value}
        </p>
      </div>
    </div>
  );
}

type ApiDocument = {
  id: string;
  filename: string;
  file_type: string;
  original_path: string;
  chunk_count: number;
};

const ACCEPTED_EXTENSIONS = new Set(["pdf", "docx", "txt"]);
const MAX_UPLOAD_BYTES = 10 * 1024 * 1024;

function DocumentsPage() {
  const [documents, setDocuments] = useState<ApiDocument[]>([]);
  const [listLoading, setListLoading] = useState(true);
  const [listError, setListError] = useState("");
  const [pendingFiles, setPendingFiles] = useState<File[]>([]);
  const [uploading, setUploading] = useState(false);
  const [uploadError, setUploadError] = useState("");
  const [notice, setNotice] = useState("");
  const [docToDelete, setDocToDelete] = useState<ApiDocument | null>(null);
  const [deleting, setDeleting] = useState(false);
  const [deleteError, setDeleteError] = useState("");
  const fileInputRef = useRef<HTMLInputElement>(null);

  const loadDocuments = async () => {
    setListLoading(true);
    setListError("");
    try {
      const response = await fetch(apiUrl("/api/v1/documents"));
      if (!response.ok) throw new Error(`Request failed with status ${response.status}`);
      const data = (await response.json()) as { documents?: ApiDocument[] };
      setDocuments(data.documents ?? []);
    } catch (err) {
      setListError(err instanceof Error ? err.message : "Failed to load documents.");
    } finally {
      setListLoading(false);
    }
  };

  useEffect(() => {
    void loadDocuments();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const handleFiles = (fileList: FileList | null) => {
    if (!fileList) return;
    const accepted: File[] = [];
    const rejected: string[] = [];
    for (const file of Array.from(fileList)) {
      const extension = file.name.toLowerCase().split(".").pop() ?? "";
      if (!ACCEPTED_EXTENSIONS.has(extension)) {
        rejected.push(`${file.name} (unsupported type)`);
      } else if (file.size > MAX_UPLOAD_BYTES) {
        rejected.push(`${file.name} (over 10 MB)`);
      } else {
        accepted.push(file);
      }
    }
    setPendingFiles((current) => [...current, ...accepted]);
    setUploadError(rejected.length > 0 ? `Skipped: ${rejected.join(", ")}` : "");
    setNotice("");
    if (fileInputRef.current) fileInputRef.current.value = "";
  };

  const uploadPending = async () => {
    if (uploading || pendingFiles.length === 0) return;
    setUploading(true);
    setUploadError("");
    setNotice("");
    let succeeded = 0;
    const failures: string[] = [];
    for (const file of pendingFiles) {
      try {
        const form = new FormData();
        form.append("file", file);
        const response = await fetch(apiUrl("/api/v1/documents/upload"), {
          method: "POST",
          body: form,
        });
        if (!response.ok) {
          const detail = await response.json().catch(() => null);
          throw new Error(detail?.detail ?? `Request failed with status ${response.status}`);
        }
        succeeded += 1;
      } catch (err) {
        failures.push(`${file.name}: ${err instanceof Error ? err.message : "upload failed"}`);
      }
    }
    setUploading(false);
    if (succeeded > 0) {
      setNotice(`Uploaded ${succeeded} document${succeeded === 1 ? "" : "s"} successfully.`);
      setPendingFiles([]);
    }
    if (failures.length > 0) {
      setUploadError(failures.join("; "));
    }
    await loadDocuments();
  };

  const confirmDelete = async () => {
    if (!docToDelete || deleting) return;
    setDeleting(true);
    setDeleteError("");
    setNotice("");
    try {
      const response = await fetch(apiUrl(`/api/v1/documents/${docToDelete.id}`), { method: "DELETE" });
      if (response.status === 404) {
        setNotice("Document was already removed.");
      } else if (!response.ok) {
        const detail = await response.json().catch(() => null);
        throw new Error(detail?.detail ?? `Request failed with status ${response.status}`);
      } else {
        setNotice(`Deleted ${docToDelete.filename}.`);
      }
      setDocToDelete(null);
      await loadDocuments();
    } catch (err) {
      setDeleteError(err instanceof Error ? err.message : "Failed to delete document.");
    } finally {
      setDeleting(false);
    }
  };

  return (
    <>
      <PageHeading title="Documents" description="Upload PDF, DOCX and TXT files to index for retrieval." />
      <section className="mb-8">
        <SectionHeading title="Add documents" detail="PDF · DOCX · TXT · MAX 10 MB" />
        <div className="flex flex-col items-start gap-4 rounded-md border border-dashed border-border bg-card p-5 sm:flex-row sm:items-center sm:justify-between sm:p-6">
          <div className="flex items-start gap-3">
            <div className="flex size-9 shrink-0 items-center justify-center rounded-md border border-border bg-background text-primary">
              <Upload className="size-4" aria-hidden="true" />
            </div>
            <div>
              <p className="text-sm font-medium">Choose source files</p>
              <p className="mt-1 text-xs leading-5 text-muted-foreground">
                Files are uploaded to the IndexForge API and chunked for search.
              </p>
            </div>
          </div>
          <input
            ref={fileInputRef}
            type="file"
            accept=".pdf,.docx,.txt,application/pdf,text/plain"
            multiple
            className="sr-only"
            aria-label="Choose PDF, DOCX, or TXT files"
            onChange={(event) => handleFiles(event.currentTarget.files)}
          />
          <Button type="button" variant="secondary" onClick={() => fileInputRef.current?.click()} className="shrink-0">
            <Upload aria-hidden="true" />
            Choose files
          </Button>
        </div>

        {pendingFiles.length > 0 && (
          <div className="mt-4 rounded-md border border-border bg-card p-4">
            <div className="mb-3 flex items-center justify-between gap-2">
              <p className="text-xs font-medium">{pendingFiles.length} file{pendingFiles.length === 1 ? "" : "s"} ready to upload</p>
              <Button type="button" size="sm" onClick={() => void uploadPending()} disabled={uploading}>
                {uploading ? <Loader2 className="animate-spin" aria-hidden="true" /> : <Upload aria-hidden="true" />}
                {uploading ? "Uploading…" : "Upload"}
              </Button>
            </div>
            <ul className="divide-y divide-border">
              {pendingFiles.map((file) => (
                <li key={`${file.name}-${file.size}-${file.lastModified}`} className="flex items-center gap-3 py-2">
                  <FileText className="size-4 shrink-0 text-primary" aria-hidden="true" />
                  <div className="min-w-0">
                    <p className="truncate text-xs font-medium">{file.name}</p>
                    <p className="mt-0.5 font-mono text-[10px] text-muted-foreground">{formatFileSize(file.size)}</p>
                  </div>
                  <Button
                    type="button"
                    variant="ghost"
                    size="icon"
                    aria-label={`Remove ${file.name}`}
                    title={`Remove ${file.name}`}
                    disabled={uploading}
                    onClick={() => setPendingFiles((files) => files.filter((item) => item !== file))}
                    className="ml-auto size-8 text-muted-foreground"
                  >
                    <X aria-hidden="true" />
                  </Button>
                </li>
              ))}
            </ul>
          </div>
        )}
        {uploadError && <p role="alert" className="mt-2 text-xs text-status-offline">{uploadError}</p>}
        {notice && <p className="mt-2 text-xs text-status-info">{notice}</p>}
      </section>

      <section>
        <SectionHeading title="Indexed documents" detail={listLoading ? "LOADING" : `${documents.length} DOCUMENTS`} />
        <div className="overflow-hidden rounded-md border border-border bg-card">
          {listLoading ? (
            <div className="flex min-h-44 items-center justify-center gap-2 px-5 py-8 text-xs text-muted-foreground">
              <Loader2 className="size-4 animate-spin" aria-hidden="true" /> Loading documents…
            </div>
          ) : listError ? (
            <EmptyState icon={FileText} title="Could not load documents" detail={listError} />
          ) : documents.length === 0 ? (
            <EmptyState
              icon={FileText}
              title="No documents indexed"
              detail="Upload PDF, DOCX, or TXT files to populate the document collection."
            />
          ) : (
            <ul className="divide-y divide-border">
              {documents.map((document) => (
                <li key={document.id} className="flex items-center gap-3 px-4 py-3">
                  <FileText className="size-4 shrink-0 text-primary" aria-hidden="true" />
                  <div className="min-w-0 flex-1">
                    <p className="truncate text-xs font-medium">{document.filename}</p>
                    <p className="mt-1 font-mono text-[10px] text-muted-foreground">
                      {document.file_type.toUpperCase()} <span className="px-1 text-border">·</span> {document.chunk_count} chunks <span className="px-1 text-border">·</span> {document.id.slice(0, 8)}
                    </p>
                  </div>
                  <StatusPill label={`${document.chunk_count} CHUNKS`} kind="info" />
                  <Button
                    type="button"
                    variant="ghost"
                    size="icon"
                    aria-label={`Delete ${document.filename}`}
                    title={`Delete ${document.filename}`}
                    onClick={() => {
                      setDeleteError("");
                      setDocToDelete(document);
                    }}
                    className="size-8 shrink-0 text-muted-foreground hover:text-status-offline"
                  >
                    <Trash2 aria-hidden="true" />
                  </Button>
                </li>
              ))}
            </ul>
          )}
        </div>
      </section>

      <AlertDialog open={docToDelete !== null} onOpenChange={(open) => { if (!open && !deleting) setDocToDelete(null); }}>
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>Delete document?</AlertDialogTitle>
            <AlertDialogDescription>
              {docToDelete
                ? `"${docToDelete.filename}" and its ${docToDelete.chunk_count} chunks will be permanently removed from the index, vector store and keyword index. This cannot be undone.`
                : ""}
            </AlertDialogDescription>
          </AlertDialogHeader>
          {deleteError && <p role="alert" className="text-xs text-status-offline">{deleteError}</p>}
          <AlertDialogFooter>
            <AlertDialogCancel disabled={deleting}>Cancel</AlertDialogCancel>
            <AlertDialogAction
              onClick={(event) => {
                event.preventDefault();
                void confirmDelete();
              }}
              disabled={deleting}
              className="bg-status-offline text-white hover:bg-status-offline/90"
            >
              {deleting ? <Loader2 className="animate-spin" aria-hidden="true" /> : <Trash2 aria-hidden="true" />}
              {deleting ? "Deleting…" : "Delete"}
            </AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>
    </>
  );
}

function formatFileSize(bytes: number) {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

type SearchMode = "semantic" | "keyword" | "hybrid";

const SEARCH_MODES: { id: SearchMode; label: string }[] = [
  { id: "semantic", label: "Semantic" },
  { id: "keyword", label: "Keyword" },
  { id: "hybrid", label: "Hybrid" },
];

type SearchResultItem = {
  chunk_id: string;
  document_id: string;
  filename: string;
  chunk_index: number;
  text: string;
  distance?: number;
  similarity?: number;
  score?: number;
  semantic_rank?: number | null;
  keyword_rank?: number | null;
  rrf_score?: number;
  rerank_score?: number | null;
  original_rrf_score?: number | null;
};

type SearchReport = {
  query: string;
  top_k: number;
  results: SearchResultItem[];
  model?: string;
  collection?: string;
  rrf_k?: number;
  rerank_applied?: boolean;
  rerank_fallback?: boolean;
};

function scoreSummary(item: SearchResultItem, mode: SearchMode): string {
  if (mode === "semantic") {
    return `sim ${formatScore(item.similarity)} · dist ${formatScore(item.distance)}`;
  }
  if (mode === "keyword") {
    return `bm25 ${formatScore(item.score)}`;
  }
  const parts = [`rrf ${formatScore(item.rrf_score)}`];
  if (item.semantic_rank != null) parts.push(`S${item.semantic_rank}`);
  if (item.keyword_rank != null) parts.push(`K${item.keyword_rank}`);
  if (item.rerank_score != null) parts.push(`rerank ${formatScore(item.rerank_score)}`);
  return parts.join(" · ");
}

function SearchPage() {
  const [mode, setMode] = useState<SearchMode>("hybrid");
  const [query, setQuery] = useState("");
  const [topK, setTopK] = useState("5");
  const [rerank, setRerank] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [report, setReport] = useState<SearchReport | null>(null);

  const runSearch = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    const trimmed = query.trim();
    if (!trimmed || loading) return;
    const parsedK = Number.parseInt(topK, 10);
    const safeTopK = Number.isFinite(parsedK) ? Math.min(50, Math.max(1, parsedK)) : 5;

    setLoading(true);
    setError("");
    try {
      const body: Record<string, unknown> = { query: trimmed, top_k: safeTopK };
      if (mode === "hybrid") body["rerank"] = rerank;
      const response = await fetch(apiUrl(`/api/v1/search/${mode}`), {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(body),
      });
      if (!response.ok) {
        const detail = await response.json().catch(() => null);
        throw new Error(detail?.detail ?? `Request failed with status ${response.status}`);
      }
      setReport((await response.json()) as SearchReport);
    } catch (err) {
      setReport(null);
      setError(err instanceof Error ? err.message : "Search request failed.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <>
      <PageHeading title="Search" description="Query indexed documents with semantic, keyword or hybrid retrieval." />
      <section className="mb-8">
        <SectionHeading title="Query" detail="SEMANTIC · KEYWORD · HYBRID" />
        <form onSubmit={runSearch} className="rounded-md border border-border bg-card p-4">
          <div className="mb-3 flex flex-wrap gap-2" role="group" aria-label="Search mode">
            {SEARCH_MODES.map((item) => (
              <Button
                key={item.id}
                type="button"
                variant={mode === item.id ? "secondary" : "outline"}
                size="sm"
                onClick={() => setMode(item.id)}
              >
                {item.label}
              </Button>
            ))}
          </div>
          <div className="flex flex-col gap-2 sm:flex-row">
            <label htmlFor="search-query" className="sr-only">Search query</label>
            <Input
              id="search-query"
              value={query}
              onChange={(event) => setQuery(event.currentTarget.value)}
              placeholder="Ask a question about your documents…"
              className="h-10 min-w-0 bg-background text-sm"
            />
            <label htmlFor="search-top-k" className="sr-only">Top K</label>
            <Input
              id="search-top-k"
              type="number"
              min={1}
              max={50}
              value={topK}
              onChange={(event) => setTopK(event.currentTarget.value)}
              className="h-10 w-20 shrink-0 bg-background font-mono text-xs"
              title="Top K results"
            />
            <Button type="submit" disabled={loading || !query.trim()} className="h-10 shrink-0">
              {loading ? <Loader2 className="animate-spin" aria-hidden="true" /> : <Search aria-hidden="true" />}
              {loading ? "Searching…" : "Search"}
            </Button>
          </div>
          {mode === "hybrid" && (
            <div className="mt-3 flex items-center gap-2">
              <Switch id="search-rerank" checked={rerank} onCheckedChange={setRerank} />
              <Label htmlFor="search-rerank" className="text-xs text-muted-foreground">
                Cross-encoder reranking
              </Label>
            </div>
          )}
        </form>
        {error && <p role="alert" className="mt-2 text-xs text-status-offline">{error}</p>}
      </section>

      {report && (
        <section className="mb-4 flex flex-wrap items-center gap-2">
          <StatusPill label={`MODE: ${mode.toUpperCase()}`} kind="info" />
          <StatusPill label={`TOP_K: ${report.top_k}`} />
          {report.model && <StatusPill label={report.model} />}
          {mode === "hybrid" && report.rerank_applied && <StatusPill label="RERANK APPLIED" kind="info" />}
          {mode === "hybrid" && report.rerank_fallback && <StatusPill label="RERANK FALLBACK" kind="offline" />}
        </section>
      )}

      <section>
        <SectionHeading
          title="Retrieved chunks"
          detail={report ? `${report.results.length} RESULTS` : "NO QUERY RUN"}
        />
        <div className="overflow-hidden rounded-md border border-border bg-card">
          {!report ? (
            <EmptyState
              icon={Search}
              title="No search results"
              detail="Run a query above to retrieve chunks from your indexed documents."
            />
          ) : report.results.length === 0 ? (
            <EmptyState
              icon={Search}
              title="No matches"
              detail={`No chunks matched "${report.query}" with the ${mode} retriever.`}
            />
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full min-w-[640px] border-collapse text-left">
                <thead>
                  <tr className="border-b border-border bg-background">
                    {["Rank", "Score", "Source", "Chunk"].map((column) => (
                      <th key={column} scope="col" className="px-4 py-3 font-mono text-[10px] font-medium uppercase text-muted-foreground">
                        {column}
                      </th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {report.results.map((item, index) => (
                    <tr key={`${item.chunk_id}-${index}`} className="border-b border-border last:border-b-0">
                      <td className="px-4 py-3 font-mono text-[10px] text-muted-foreground">{index + 1}</td>
                      <td className="px-4 py-3 font-mono text-[10px] text-foreground">{scoreSummary(item, mode)}</td>
                      <td className="px-4 py-3">
                        <p className="truncate text-xs font-medium">{item.filename}</p>
                        <p className="mt-0.5 font-mono text-[10px] text-muted-foreground">
                          chunk {item.chunk_index} · {item.document_id.slice(0, 8)}
                        </p>
                      </td>
                      <td className="max-w-72 px-4 py-3">
                        <p className="line-clamp-3 text-xs leading-5 text-muted-foreground">{item.text}</p>
                        <p className="mt-1 truncate font-mono text-[10px] text-muted-foreground" title={item.chunk_id}>
                          {item.chunk_id.slice(0, 8)}
                        </p>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      </section>
    </>
  );
}

type InspectMatch = {
  rank: number;
  chunk_id: string;
  document_id: string;
  filename: string;
  chunk_index: number;
  text: string;
  similarity?: number | null;
  distance?: number | null;
  score?: number | null;
  rrf_score?: number | null;
  semantic_rank?: number | null;
  keyword_rank?: number | null;
  rerank_score?: number | null;
  original_rrf_score?: number | null;
};

type InspectReport = {
  query: string;
  top_k: number;
  rerank: boolean;
  rerank_applied: boolean;
  rerank_fallback: boolean;
  semantic: InspectMatch[];
  keyword: InspectMatch[];
  hybrid: InspectMatch[];
  final: InspectMatch[];
};

function formatScore(value: number | null | undefined, digits = 4) {
  return typeof value === "number" ? value.toFixed(digits) : "—";
}

type AskSource = {
  chunk_id: string;
  document_id: string;
  filename: string;
  chunk_index: number;
  score: number | null;
};

type AskReport = {
  query: string;
  strategy: string;
  top_k: number;
  rerank: boolean;
  rerank_applied: boolean;
  rerank_fallback: boolean;
  answer: string;
  sources: AskSource[];
  context_chunks: number;
  llm_model: string | null;
  llm_used: boolean;
  generated_at: string;
};

const ASK_STRATEGIES = [
  { value: "hybrid", label: "Hybrid (RRF)" },
  { value: "semantic", label: "Semantic" },
  { value: "keyword", label: "BM25 Keyword" },
] as const;

function AskPage() {
  const [query, setQuery] = useState("");
  const [strategy, setStrategy] = useState<(typeof ASK_STRATEGIES)[number]["value"]>("hybrid");
  const [topK, setTopK] = useState("5");
  const [rerank, setRerank] = useState(true);
  const [loading, setLoading] = useState(false);
  const [pdfLoading, setPdfLoading] = useState(false);
  const [error, setError] = useState("");
  const [report, setReport] = useState<AskReport | null>(null);
  const [copied, setCopied] = useState(false);

  const generate = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    const trimmed = query.trim();
    if (!trimmed || loading) return;

    const parsedTopK = Number.parseInt(topK, 10);
    const safeTopK = Number.isFinite(parsedTopK) ? Math.min(50, Math.max(1, parsedTopK)) : 5;

    setLoading(true);
    setError("");
    setCopied(false);
    try {
      const response = await fetch(apiUrl("/api/v1/ask"), {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ query: trimmed, strategy, top_k: safeTopK, rerank }),
      });
      if (!response.ok) {
        const detail = await response.json().catch(() => null);
        throw new Error(detail?.detail ?? `Request failed with status ${response.status}`);
      }
      setReport((await response.json()) as AskReport);
    } catch (err) {
      setReport(null);
      setError(err instanceof Error ? err.message : "Answer generation failed.");
    } finally {
      setLoading(false);
    }
  };

  const copyAnswer = async () => {
    if (!report) return;
    try {
      await navigator.clipboard.writeText(report.answer);
      setCopied(true);
      window.setTimeout(() => setCopied(false), 1600);
    } catch {
      setCopied(false);
    }
  };

  const downloadPdf = async () => {
    if (!report || pdfLoading) return;
    setPdfLoading(true);
    setError("");
    try {
      const response = await fetch(apiUrl("/api/v1/ask/pdf"), {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          query: report.query,
          answer: report.answer,
          sources: report.sources,
          strategy: report.strategy,
          top_k: report.top_k,
          rerank: report.rerank,
          rerank_applied: report.rerank_applied,
          context_chunks: report.context_chunks,
          llm_model: report.llm_model,
          generated_at: report.generated_at,
        }),
      });
      if (!response.ok) {
        const detail = await response.json().catch(() => null);
        throw new Error(detail?.detail ?? `Request failed with status ${response.status}`);
      }
      const blob = await response.blob();
      const url = URL.createObjectURL(blob);
      const anchor = document.createElement("a");
      anchor.href = url;
      anchor.download = "indexforge-answer.pdf";
      anchor.click();
      URL.revokeObjectURL(url);
    } catch (err) {
      setError(err instanceof Error ? err.message : "PDF download failed.");
    } finally {
      setPdfLoading(false);
    }
  };

  return (
    <>
      <PageHeading
        title="Ask IndexForge"
        description="Ask a question and get a grounded answer generated from your indexed documents."
      />
      <section className="mb-8">
        <SectionHeading title="Ask a question" detail="RETRIEVAL → RERANK → LLM" />
        <form onSubmit={generate} className="rounded-md border border-border bg-card p-4">
          <label htmlFor="ask-query" className="sr-only">Question</label>
          <textarea
            id="ask-query"
            value={query}
            onChange={(event) => setQuery(event.currentTarget.value)}
            placeholder="Ask a question about your uploaded documents…"
            rows={3}
            className="mb-3 w-full rounded-md border border-input bg-background px-3 py-2 text-sm text-foreground outline-hidden focus-visible:ring-1 focus-visible:ring-ring"
          />
          <div className="flex flex-col gap-2 sm:flex-row sm:items-center">
            <label htmlFor="ask-strategy" className="sr-only">Retrieval strategy</label>
            <select
              id="ask-strategy"
              value={strategy}
              onChange={(event) => setStrategy(event.currentTarget.value as typeof strategy)}
              className="h-10 rounded-md border border-input bg-background px-2 font-mono text-xs text-foreground outline-hidden focus-visible:ring-1 focus-visible:ring-ring"
            >
              {ASK_STRATEGIES.map((option) => (
                <option key={option.value} value={option.value}>{option.label}</option>
              ))}
            </select>
            <label htmlFor="ask-top-k" className="sr-only">Top K</label>
            <Input
              id="ask-top-k"
              type="number"
              min={1}
              max={50}
              value={topK}
              onChange={(event) => setTopK(event.currentTarget.value)}
              className="h-10 w-20 shrink-0 bg-background font-mono text-xs"
              title="Context chunks"
            />
            <div className="flex items-center gap-2 sm:ml-auto">
              <Switch id="ask-rerank" checked={rerank} onCheckedChange={setRerank} />
              <Label htmlFor="ask-rerank" className="text-xs text-muted-foreground">Rerank</Label>
            </div>
            <Button type="submit" disabled={loading || !query.trim()} className="h-10 shrink-0">
              {loading ? <Loader2 className="animate-spin" aria-hidden="true" /> : <Bot aria-hidden="true" />}
              {loading ? "Generating…" : "Generate Answer"}
            </Button>
          </div>
        </form>
        {error && <p role="alert" className="mt-2 text-xs text-status-offline">{error}</p>}
      </section>

      {!report && !loading && !error && (
        <section>
          <div className="rounded-md border border-border bg-card">
            <EmptyState
              icon={Bot}
              title="No answer yet"
              detail="Enter a question above. IndexForge retrieves relevant chunks, optionally reranks them, and generates a grounded answer with source references."
            />
          </div>
        </section>
      )}

      {report && (
        <section className="space-y-6">
          <div className="flex flex-wrap items-center gap-2">
            <StatusPill label={`STRATEGY: ${report.strategy.toUpperCase()}`} kind="info" />
            <StatusPill label={`TOP_K: ${report.top_k}`} />
            {report.rerank ? (
              report.rerank_applied ? (
                <StatusPill label="RERANK APPLIED" kind="info" />
              ) : report.rerank_fallback ? (
                <StatusPill label="RERANK FALLBACK" kind="offline" />
              ) : (
                <StatusPill label="RERANK INACTIVE" />
              )
            ) : (
              <StatusPill label="RERANK OFF" />
            )}
            <StatusPill label={`CHUNKS: ${report.context_chunks}`} />
            {report.llm_model && <StatusPill label={`LLM: ${report.llm_model}`} />}
          </div>

          <div className="rounded-md border border-border bg-card">
            <div className="flex items-center justify-between border-b border-border px-4 py-3">
              <h2 className="text-sm font-semibold">Answer</h2>
              <div className="flex items-center gap-2">
                <Button type="button" variant="outline" size="sm" onClick={() => void copyAnswer()}>
                  {copied ? <Check aria-hidden="true" /> : <Copy aria-hidden="true" />}
                  {copied ? "Copied" : "Copy Answer"}
                </Button>
                <Button type="button" variant="outline" size="sm" onClick={() => void downloadPdf()} disabled={pdfLoading}>
                  {pdfLoading ? <Loader2 className="animate-spin" aria-hidden="true" /> : <Download aria-hidden="true" />}
                  {pdfLoading ? "Preparing…" : "Download PDF"}
                </Button>
              </div>
            </div>
            <div className="px-4 py-4">
              <p className="whitespace-pre-wrap text-sm leading-6 text-foreground">{report.answer}</p>
            </div>
          </div>

          <div className="rounded-md border border-border bg-card">
            <div className="border-b border-border px-4 py-3">
              <h2 className="text-sm font-semibold">Sources</h2>
            </div>
            {report.sources.length === 0 ? (
              <EmptyState icon={FileText} title="No sources" detail="No document chunks were used for this answer." />
            ) : (
              <ul className="divide-y divide-border">
                {report.sources.map((source, index) => (
                  <li key={source.chunk_id} className="flex items-center gap-3 px-4 py-3">
                    <span className="flex size-6 shrink-0 items-center justify-center rounded-sm border border-border bg-background font-mono text-[10px] text-muted-foreground">
                      {index + 1}
                    </span>
                    <div className="min-w-0 flex-1">
                      <p className="truncate text-xs font-medium">{source.filename}</p>
                      <p className="mt-0.5 font-mono text-[10px] text-muted-foreground">
                        chunk {source.chunk_index} · {source.chunk_id}
                      </p>
                    </div>
                    {source.score != null && (
                      <span className="shrink-0 font-mono text-[10px] text-muted-foreground">
                        {source.score.toFixed(4)}
                      </span>
                    )}
                  </li>
                ))}
              </ul>
            )}
          </div>
        </section>
      )}
    </>
  );
}

function InspectorPage() {
  const [query, setQuery] = useState("");
  const [topK, setTopK] = useState("5");
  const [rerank, setRerank] = useState(true);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [report, setReport] = useState<InspectReport | null>(null);

  const [evalDatasets, setEvalDatasets] = useState<EvalDataset[]>([]);
  const [evalDatasetId, setEvalDatasetId] = useState(() => {
    try {
      return window.localStorage.getItem("if-eval-dataset") ?? "";
    } catch {
      return "";
    }
  });
  const [addingToEval, setAddingToEval] = useState(false);
  const [evalAddStatus, setEvalAddStatus] = useState<{ kind: "ok" | "error"; text: string } | null>(null);

  useEffect(() => {
    let cancelled = false;
    const loadDatasets = async () => {
      try {
        const response = await fetch(apiUrl("/api/v1/evaluations/datasets"));
        if (!response.ok) return;
        const items = (await response.json()) as EvalDataset[];
        if (cancelled) return;
        setEvalDatasets(items);
        setEvalDatasetId((current) => {
          if (current && items.some((item) => item.id === current)) return current;
          return items[0]?.id ?? "";
        });
      } catch {
        // Evaluation datasets are optional for inspection.
      }
    };
    void loadDatasets();
    return () => {
      cancelled = true;
    };
  }, []);

  useEffect(() => {
    try {
      if (evalDatasetId) window.localStorage.setItem("if-eval-dataset", evalDatasetId);
    } catch {
      // localStorage may be unavailable; selection still works in-memory.
    }
  }, [evalDatasetId]);

  const addToEvaluation = async () => {
    if (!report || !evalDatasetId || addingToEval) return;
    setAddingToEval(true);
    setEvalAddStatus(null);
    try {
      const response = await fetch(
        apiUrl(`/api/v1/evaluations/datasets/${evalDatasetId}/queries`),
        {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ query: report.query, relevant_chunk_ids: [] }),
        },
      );
      if (!response.ok) {
        const detail = await response.json().catch(() => null);
        throw new Error(detail?.detail ?? `Request failed with status ${response.status}`);
      }
      const dataset = (await response.json()) as EvalDatasetDetail;
      setEvalDatasets((current) =>
        current.map((item) =>
          item.id === dataset.id ? { ...item, query_count: dataset.queries.length } : item,
        ),
      );
      setEvalAddStatus({
        kind: "ok",
        text: `Added "${report.query}" to ${dataset.name} (${dataset.queries.length} questions). Assign ground-truth chunks in Evaluation Lab.`,
      });
    } catch (err) {
      setEvalAddStatus({
        kind: "error",
        text: err instanceof Error ? err.message : "Failed to add query to evaluation dataset.",
      });
    } finally {
      setAddingToEval(false);
    }
  };

  const runInspection = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    const trimmed = query.trim();
    if (!trimmed || loading) return;

    const parsedTopK = Number.parseInt(topK, 10);
    const safeTopK = Number.isFinite(parsedTopK) ? Math.min(50, Math.max(1, parsedTopK)) : 5;

    setLoading(true);
    setError("");
    try {
      const response = await fetch(apiUrl("/api/v1/search/inspect"), {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ query: trimmed, top_k: safeTopK, rerank }),
      });
      if (!response.ok) {
        const detail = await response.json().catch(() => null);
        throw new Error(detail?.detail ?? `Request failed with status ${response.status}`);
      }
      setReport((await response.json()) as InspectReport);
    } catch (err) {
      setReport(null);
      setError(err instanceof Error ? err.message : "Inspection request failed.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <>
      <PageHeading title="Retrieval Inspector" description="Review semantic, keyword, hybrid and reranked rankings for a query." />
      <section className="mb-8">
        <SectionHeading title="Inspect query" detail="FULL PIPELINE" />
        <form onSubmit={runInspection} className="rounded-md border border-border bg-card p-4">
          <div className="flex flex-col gap-2 sm:flex-row">
            <label htmlFor="inspect-query" className="sr-only">Inspection query</label>
            <Input
              id="inspect-query"
              value={query}
              onChange={(event) => setQuery(event.currentTarget.value)}
              placeholder="Enter a query to inspect…"
              className="h-10 min-w-0 bg-background text-sm"
            />
            <label htmlFor="inspect-top-k" className="sr-only">Top K</label>
            <Input
              id="inspect-top-k"
              type="number"
              min={1}
              max={50}
              value={topK}
              onChange={(event) => setTopK(event.currentTarget.value)}
              className="h-10 w-20 shrink-0 bg-background font-mono text-xs"
              title="Top K results per stage"
            />
            <Button type="submit" disabled={loading || !query.trim()} className="h-10 shrink-0">
              {loading ? <Loader2 className="animate-spin" aria-hidden="true" /> : <ScanSearch aria-hidden="true" />}
              {loading ? "Inspecting…" : "Inspect"}
            </Button>
          </div>
          <div className="mt-3 flex items-center gap-2">
            <Switch id="inspect-rerank" checked={rerank} onCheckedChange={setRerank} />
            <Label htmlFor="inspect-rerank" className="text-xs text-muted-foreground">
              Cross-encoder reranking
            </Label>
          </div>
        </form>
        {error && <p role="alert" className="mt-2 text-xs text-status-offline">{error}</p>}
      </section>

      {report && (
        <section className="mb-4 flex flex-wrap items-center gap-2">
          <StatusPill label={`QUERY: ${report.query}`} kind="info" />
          <StatusPill label={`TOP_K: ${report.top_k}`} />
          {report.rerank ? (
            report.rerank_applied ? (
              <StatusPill label="RERANK APPLIED" kind="info" />
            ) : report.rerank_fallback ? (
              <StatusPill label="RERANK FALLBACK" kind="offline" />
            ) : (
              <StatusPill label="RERANK INACTIVE" />
            )
          ) : (
            <StatusPill label="RERANK OFF" />
          )}
        </section>
      )}

      {report && (
        <section className="mb-8 rounded-md border border-border bg-card p-4">
          <div className="flex flex-col gap-3 sm:flex-row sm:items-center">
            <div className="min-w-0 flex-1">
              <p className="text-xs font-medium">Add to Evaluation</p>
              <p className="mt-0.5 text-xs text-muted-foreground">
                Save this query to an evaluation dataset, then assign ground-truth chunks in Evaluation Lab.
              </p>
            </div>
            <div className="flex shrink-0 items-center gap-2">
              <label htmlFor="inspect-eval-dataset" className="sr-only">Evaluation dataset</label>
              <select
                id="inspect-eval-dataset"
                value={evalDatasetId}
                onChange={(event) => setEvalDatasetId(event.currentTarget.value)}
                className="h-9 rounded-md border border-input bg-background px-2 text-xs text-foreground outline-hidden focus-visible:ring-1 focus-visible:ring-ring"
              >
                {evalDatasets.length === 0 && <option value="">No datasets</option>}
                {evalDatasets.map((dataset) => (
                  <option key={dataset.id} value={dataset.id}>
                    {dataset.name} ({dataset.query_count})
                  </option>
                ))}
              </select>
              <Button
                type="button"
                variant="outline"
                size="sm"
                className="h-9"
                disabled={!evalDatasetId || addingToEval}
                onClick={() => void addToEvaluation()}
              >
                {addingToEval ? <Loader2 className="animate-spin" aria-hidden="true" /> : <Database aria-hidden="true" />}
                {addingToEval ? "Adding…" : "Add to Evaluation"}
              </Button>
            </div>
          </div>
          {evalAddStatus && (
            <p
              role={evalAddStatus.kind === "error" ? "alert" : "status"}
              className={`mt-2 text-xs ${evalAddStatus.kind === "error" ? "text-status-offline" : "text-status-online"}`}
            >
              {evalAddStatus.text}
            </p>
          )}
        </section>
      )}

      {!report && !loading && !error && (
        <section>
          <div className="rounded-md border border-border bg-card">
            <EmptyState
              icon={ScanSearch}
              title="No inspection yet"
              detail="Enter a query above to inspect semantic, keyword, hybrid and reranked rankings."
            />
          </div>
        </section>
      )}

      {report && (
        <div className="grid gap-6 xl:grid-cols-2">
          <RankingSection
            title="Semantic"
            detail="COSINE SIMILARITY"
            items={report.semantic}
            scoreHeader="Similarity"
            renderScore={(item) => formatScore(item.similarity)}
          />
          <RankingSection
            title="Keyword (BM25)"
            detail="BM25 SCORE"
            items={report.keyword}
            scoreHeader="BM25"
            renderScore={(item) => formatScore(item.score)}
          />
          <RankingSection
            title="Hybrid (RRF)"
            detail="RECIPROCAL RANK FUSION"
            items={report.hybrid}
            scoreHeader="RRF"
            renderScore={(item) =>
              `${formatScore(item.rrf_score)} · S${item.semantic_rank ?? "—"} K${item.keyword_rank ?? "—"}`
            }
          />
          <RankingSection
            title="Final"
            detail={report.rerank_applied ? "CROSS-ENCODER RERANKED" : "HYBRID ORDER"}
            items={report.final}
            scoreHeader="Score"
            renderScore={(item) =>
              item.rerank_score != null
                ? `${formatScore(item.rerank_score)} · RRF ${formatScore(item.original_rrf_score)}`
                : formatScore(item.rrf_score)
            }
          />
        </div>
      )}
    </>
  );
}

function CopyIdButton({ value }: { value: string }) {
  const [copied, setCopied] = useState(false);

  const copy = async () => {
    try {
      await navigator.clipboard.writeText(value);
      setCopied(true);
      window.setTimeout(() => setCopied(false), 1500);
    } catch {
      setCopied(false);
    }
  };

  return (
    <button
      type="button"
      onClick={() => void copy()}
      aria-label={copied ? "Chunk ID copied" : "Copy chunk ID"}
      title={copied ? "Copied" : "Copy chunk ID"}
      className="inline-flex size-5 shrink-0 items-center justify-center rounded text-muted-foreground transition-colors hover:bg-accent hover:text-foreground"
    >
      {copied ? <Check className="size-3" aria-hidden="true" /> : <Copy className="size-3" aria-hidden="true" />}
    </button>
  );
}

function RankingSection({
  title,
  detail,
  items,
  scoreHeader,
  renderScore,
}: {
  title: string;
  detail: string;
  items: InspectMatch[];
  scoreHeader: string;
  renderScore: (item: InspectMatch) => string;
}) {
  return (
    <section>
      <SectionHeading title={title} detail={detail} />
      <div className="overflow-hidden rounded-md border border-border bg-card">
        {items.length === 0 ? (
          <EmptyState icon={Search} title="No results" detail="This retrieval stage returned no chunks." />
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full min-w-[560px] border-collapse text-left">
              <thead>
                <tr className="border-b border-border bg-background">
                  {["Rank", scoreHeader, "Source", "Chunk"].map((column) => (
                    <th key={column} scope="col" className="px-4 py-3 font-mono text-[10px] font-medium uppercase text-muted-foreground">
                      {column}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {items.map((item) => (
                  <tr key={`${item.chunk_id}-${item.rank}`} className="border-b border-border last:border-b-0">
                    <td className="px-4 py-3 font-mono text-[10px] text-muted-foreground">{item.rank}</td>
                    <td className="px-4 py-3 font-mono text-[10px] text-foreground">{renderScore(item)}</td>
                    <td className="px-4 py-3">
                      <p className="truncate text-xs font-medium">{item.filename}</p>
                      <p className="mt-0.5 font-mono text-[10px] text-muted-foreground">
                        doc {item.document_id.slice(0, 8)} · chunk {item.chunk_index}
                      </p>
                    </td>
                    <td className="max-w-72 px-4 py-3">
                      <p className="truncate text-xs text-muted-foreground" title={item.text}>{item.text}</p>
                      <div className="mt-0.5 flex items-center gap-1">
                        <p className="break-all font-mono text-[10px] text-muted-foreground" title={item.chunk_id}>
                          {item.chunk_id}
                        </p>
                        <CopyIdButton value={item.chunk_id} />
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </section>
  );
}

function EvaluationPage() {
  const [datasets, setDatasets] = useState<EvalDataset[]>([]);
  const [datasetsLoading, setDatasetsLoading] = useState(true);
  const [datasetsError, setDatasetsError] = useState("");
  const [datasetName, setDatasetName] = useState("");
  const [datasetJson, setDatasetJson] = useState("");
  const [creating, setCreating] = useState(false);
  const [createError, setCreateError] = useState("");
  const [selectedDatasetId, setSelectedDatasetId] = useState("");
  const [kValue, setKValue] = useState("5");
  const [running, setRunning] = useState(false);
  const [runStatus, setRunStatus] = useState<RunStatus>("ready");
  const [runError, setRunError] = useState("");
  const [report, setReport] = useState<EvalReport | null>(null);
  const runIdRef = useRef(0);
  const fileInputRef = useRef<HTMLInputElement>(null);

  const [relabelOpen, setRelabelOpen] = useState(false);
  const [relabelDataset, setRelabelDataset] = useState<EvalDatasetDetail | null>(null);
  const [indexedChunks, setIndexedChunks] = useState<IndexedChunk[]>([]);
  const [relabelLoading, setRelabelLoading] = useState(false);
  const [relabelError, setRelabelError] = useState("");
  const [relabelSaving, setRelabelSaving] = useState(false);
  const [chunkFilter, setChunkFilter] = useState("");

  const [editOpen, setEditOpen] = useState(false);
  const [editDataset, setEditDataset] = useState<EvalDatasetDetail | null>(null);
  const [editRows, setEditRows] = useState<{ query: string; idsText: string }[]>([]);
  const [editLoading, setEditLoading] = useState(false);
  const [editError, setEditError] = useState("");
  const [editSaving, setEditSaving] = useState(false);

  const [datasetToDelete, setDatasetToDelete] = useState<EvalDataset | null>(null);
  const [deletingDataset, setDeletingDataset] = useState(false);
  const [deleteDatasetError, setDeleteDatasetError] = useState("");

  const selectedDataset = datasets.find((dataset) => dataset.id === selectedDatasetId) ?? null;

  const [datasetDetail, setDatasetDetail] = useState<EvalDatasetDetail | null>(null);
  const [detailLoading, setDetailLoading] = useState(false);

  const refreshDatasets = async () => {
    setDatasetsLoading(true);
    setDatasetsError("");
    try {
      const response = await fetch(apiUrl("/api/v1/evaluations/datasets"));
      if (!response.ok) throw new Error(`Request failed with status ${response.status}`);
      const items = (await response.json()) as EvalDataset[];
      setDatasets(items);
      setSelectedDatasetId((current) => current || items[0]?.id || "");
    } catch (err) {
      setDatasetsError(err instanceof Error ? err.message : "Failed to load datasets.");
    } finally {
      setDatasetsLoading(false);
    }
  };

  useEffect(() => {
    void refreshDatasets();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  useEffect(() => {
    if (!selectedDatasetId) {
      setDatasetDetail(null);
      return;
    }
    let cancelled = false;
    const loadDetail = async () => {
      setDetailLoading(true);
      try {
        const response = await fetch(apiUrl(`/api/v1/evaluations/datasets/${selectedDatasetId}`));
        if (!response.ok) throw new Error(`Request failed with status ${response.status}`);
        const detail = (await response.json()) as EvalDatasetDetail;
        if (!cancelled) setDatasetDetail(detail);
      } catch {
        if (!cancelled) setDatasetDetail(null);
      } finally {
        if (!cancelled) setDetailLoading(false);
      }
    };
    void loadDetail();
    return () => {
      cancelled = true;
    };
  }, [selectedDatasetId, datasets]);

  const unlabeledQueries =
    datasetDetail?.queries.filter((query) => query.relevant_chunk_ids.length === 0) ?? [];
  const runBlocked = unlabeledQueries.length > 0;

  const handleDatasetFile = async (file: File | undefined) => {
    if (!file) return;
    try {
      setDatasetJson(await file.text());
      setCreateError("");
    } catch {
      setCreateError("Could not read the selected file.");
    }
    if (fileInputRef.current) fileInputRef.current.value = "";
  };

  const createDataset = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (creating) return;
    let parsed: unknown;
    try {
      parsed = JSON.parse(datasetJson);
    } catch {
      setCreateError("Dataset JSON is invalid.");
      return;
    }
    const queries = Array.isArray(parsed)
      ? parsed
      : (parsed as { queries?: unknown })?.queries;
    if (!Array.isArray(queries) || queries.length === 0) {
      setCreateError('Dataset JSON must contain a non-empty "queries" array.');
      return;
    }
    setCreating(true);
    setCreateError("");
    try {
      const response = await fetch(apiUrl("/api/v1/evaluations/datasets"), {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ name: datasetName.trim() || "uploaded-dataset", queries }),
      });
      if (!response.ok) {
        const detail = await response.json().catch(() => null);
        throw new Error(detail?.detail ?? `Request failed with status ${response.status}`);
      }
      const created = (await response.json()) as EvalDataset;
      setDatasetName("");
      setDatasetJson("");
      await refreshDatasets();
      setSelectedDatasetId(created.id);
    } catch (err) {
      setCreateError(err instanceof Error ? err.message : "Failed to create dataset.");
    } finally {
      setCreating(false);
    }
  };

  const runEvaluation = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (running || !selectedDatasetId || runBlocked) return;
    const parsedK = Number.parseInt(kValue, 10);
    const k = Number.isFinite(parsedK) ? Math.min(50, Math.max(1, parsedK)) : 5;
    const runId = ++runIdRef.current;
    setRunning(true);
    setRunStatus("running");
    setRunError("");
    setReport(null);
    try {
      const response = await fetch(apiUrl("/api/v1/evaluations/run"), {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ dataset_id: selectedDatasetId, k }),
      });
      if (!response.ok) {
        const detail = await response.json().catch(() => null);
        throw new Error(detail?.detail ?? `Request failed with status ${response.status}`);
      }
      const nextReport = (await response.json()) as EvalReport;
      if (runIdRef.current !== runId) return;
      setReport(nextReport);
      setRunStatus("completed");
    } catch (err) {
      if (runIdRef.current !== runId) return;
      setReport(null);
      setRunError(err instanceof Error ? err.message : "Evaluation run failed.");
      setRunStatus("failed");
    } finally {
      if (runIdRef.current === runId) setRunning(false);
    }
  };

  const clearResults = () => {
    runIdRef.current += 1;
    setRunning(false);
    setRunStatus("ready");
    setRunError("");
    setReport(null);
  };

  const confirmDeleteDataset = async () => {
    if (!datasetToDelete || deletingDataset) return;
    setDeletingDataset(true);
    setDeleteDatasetError("");
    const wasSelected = datasetToDelete.id === selectedDatasetId;
    try {
      const response = await fetch(apiUrl(`/api/v1/evaluations/datasets/${datasetToDelete.id}`), {
        method: "DELETE",
      });
      if (!response.ok) {
        const detail = await response.json().catch(() => null);
        throw new Error(detail?.detail ?? `Request failed with status ${response.status}`);
      }
      setDatasetToDelete(null);
      if (wasSelected) {
        setSelectedDatasetId("");
        setDatasetDetail(null);
        setRelabelOpen(false);
        setRelabelDataset(null);
        setRelabelError("");
        setEditOpen(false);
        setEditDataset(null);
        setEditRows([]);
        setEditError("");
        clearResults();
      }
      await refreshDatasets();
      if (wasSelected) setSelectedDatasetId("");
    } catch (err) {
      setDeleteDatasetError(err instanceof Error ? err.message : "Failed to delete dataset.");
    } finally {
      setDeletingDataset(false);
    }
  };

  const openRelabel = async () => {
    if (!selectedDatasetId) return;
    setEditOpen(false);
    setEditDataset(null);
    setRelabelOpen(true);
    setRelabelLoading(true);
    setRelabelError("");
    try {
      const [datasetRes, chunksRes] = await Promise.all([
        fetch(apiUrl(`/api/v1/evaluations/datasets/${selectedDatasetId}`)),
        fetch(apiUrl("/api/v1/evaluations/indexed-chunks")),
      ]);
      if (!datasetRes.ok) throw new Error(`Dataset request failed with status ${datasetRes.status}`);
      if (!chunksRes.ok) throw new Error(`Chunks request failed with status ${chunksRes.status}`);
      setRelabelDataset((await datasetRes.json()) as EvalDatasetDetail);
      setIndexedChunks((await chunksRes.json()) as IndexedChunk[]);
    } catch (err) {
      setRelabelError(err instanceof Error ? err.message : "Failed to load relabel data.");
    } finally {
      setRelabelLoading(false);
    }
  };

  const toggleRelabelChunk = (queryIndex: number, chunkId: string) => {
    setRelabelDataset((current) => {
      if (!current) return current;
      const queries = current.queries.map((query, index) => {
        if (index !== queryIndex) return query;
        const ids = query.relevant_chunk_ids;
        return {
          ...query,
          relevant_chunk_ids: ids.includes(chunkId)
            ? ids.filter((id) => id !== chunkId)
            : [...ids, chunkId],
        };
      });
      return { ...current, queries };
    });
  };

  const openEditQuestions = async () => {
    if (!selectedDatasetId) return;
    setRelabelOpen(false);
    setRelabelDataset(null);
    setEditOpen(true);
    setEditLoading(true);
    setEditError("");
    try {
      const response = await fetch(apiUrl(`/api/v1/evaluations/datasets/${selectedDatasetId}`));
      if (!response.ok) throw new Error(`Request failed with status ${response.status}`);
      const dataset = (await response.json()) as EvalDatasetDetail;
      setEditDataset(dataset);
      setEditRows(
        dataset.queries.map((query) => ({
          query: query.query,
          idsText: query.relevant_chunk_ids.join(", "),
        })),
      );
    } catch (err) {
      setEditError(err instanceof Error ? err.message : "Failed to load dataset.");
    } finally {
      setEditLoading(false);
    }
  };

  const updateEditRow = (index: number, patch: Partial<{ query: string; idsText: string }>) => {
    setEditRows((rows) => rows.map((row, i) => (i === index ? { ...row, ...patch } : row)));
  };

  const saveEditQuestions = async () => {
    if (!editDataset || editSaving) return;
    const queries = editRows
      .map((row) => ({
        query: row.query.trim(),
        relevant_chunk_ids: row.idsText
          .split(",")
          .map((id) => id.trim())
          .filter(Boolean),
      }))
      .filter((row) => row.query || row.relevant_chunk_ids.length > 0);
    if (queries.length === 0) {
      setEditError("A dataset must keep at least one question. Create a new dataset instead of deleting all questions.");
      return;
    }
    for (const row of queries) {
      if (!row.query) {
        setEditError("Every question needs non-empty text.");
        return;
      }
      if (row.relevant_chunk_ids.length === 0) {
        setEditError(`Question "${row.query.slice(0, 40)}" needs at least one relevant chunk id. Use Relabel to pick chunks.`);
        return;
      }
    }
    setEditSaving(true);
    setEditError("");
    try {
      const response = await fetch(apiUrl(`/api/v1/evaluations/datasets/${editDataset.id}`), {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ name: editDataset.name, queries }),
      });
      if (!response.ok) {
        const detail = await response.json().catch(() => null);
        throw new Error(detail?.detail ?? `Request failed with status ${response.status}`);
      }
      setEditOpen(false);
      setEditDataset(null);
      setEditRows([]);
      clearResults();
      await refreshDatasets();
    } catch (err) {
      setEditError(err instanceof Error ? err.message : "Failed to save questions.");
    } finally {
      setEditSaving(false);
    }
  };

  const saveRelabel = async () => {
    if (!relabelDataset || relabelSaving) return;
    setRelabelSaving(true);
    setRelabelError("");
    try {
      const response = await fetch(apiUrl(`/api/v1/evaluations/datasets/${relabelDataset.id}`), {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          name: relabelDataset.name,
          queries: relabelDataset.queries.map((query) => ({
            query: query.query,
            relevant_chunk_ids: query.relevant_chunk_ids,
          })),
        }),
      });
      if (!response.ok) {
        const detail = await response.json().catch(() => null);
        throw new Error(detail?.detail ?? `Request failed with status ${response.status}`);
      }
      setRelabelOpen(false);
      setRelabelDataset(null);
      clearResults();
      await refreshDatasets();
    } catch (err) {
      setRelabelError(err instanceof Error ? err.message : "Failed to save labels.");
    } finally {
      setRelabelSaving(false);
    }
  };

  return (
    <>
      <PageHeading title="Evaluation" description="Measure retrieval quality with labelled datasets across all strategies." />

      <section className="mb-8">
        <SectionHeading title="Datasets" detail={`${datasets.length} AVAILABLE`} />
        <div className="grid gap-4 lg:grid-cols-2">
          <form onSubmit={createDataset} className="rounded-md border border-border bg-card p-4">
            <p className="mb-3 text-xs font-medium">Create dataset</p>
            <label htmlFor="eval-dataset-name" className="mb-1 block text-xs text-muted-foreground">Name</label>
            <Input
              id="eval-dataset-name"
              value={datasetName}
              onChange={(event) => setDatasetName(event.currentTarget.value)}
              placeholder="my-eval-set"
              className="mb-3 h-9 bg-background text-sm"
            />
            <label htmlFor="eval-dataset-json" className="mb-1 block text-xs text-muted-foreground">
              Queries JSON — {"{"} "queries": [{"{"} "query": "…", "relevant_chunk_ids": ["…"] {"}"}] {"}"}
            </label>
            <textarea
              id="eval-dataset-json"
              value={datasetJson}
              onChange={(event) => setDatasetJson(event.currentTarget.value)}
              placeholder='{"queries": [{"query": "…", "relevant_chunk_ids": ["chunk-id"]}]}'
              spellCheck={false}
              className="mb-3 h-28 w-full rounded-md border border-input bg-background px-3 py-2 font-mono text-xs text-foreground outline-hidden focus-visible:ring-1 focus-visible:ring-ring"
            />
            <div className="flex flex-wrap items-center gap-2">
              <input
                ref={fileInputRef}
                type="file"
                accept=".json,application/json"
                className="sr-only"
                aria-label="Upload dataset JSON file"
                onChange={(event) => void handleDatasetFile(event.currentTarget.files?.[0])}
              />
              <Button type="button" variant="outline" size="sm" onClick={() => fileInputRef.current?.click()}>
                <Upload aria-hidden="true" />
                Upload JSON
              </Button>
              <Button type="submit" size="sm" disabled={creating || !datasetJson.trim()}>
                {creating ? <Loader2 className="animate-spin" aria-hidden="true" /> : <Database aria-hidden="true" />}
                {creating ? "Creating…" : "Create dataset"}
              </Button>
            </div>
            {createError && <p role="alert" className="mt-2 text-xs text-status-offline">{createError}</p>}
          </form>

          <div className="rounded-md border border-border bg-card p-4">
            <div className="mb-3 flex items-center justify-between gap-2">
              <p className="text-xs font-medium">Saved datasets</p>
              <Button type="button" variant="ghost" size="sm" onClick={() => void refreshDatasets()} disabled={datasetsLoading}>
                Refresh
              </Button>
            </div>
            {datasetsLoading ? (
              <p className="flex items-center gap-2 text-xs text-muted-foreground">
                <Loader2 className="size-3.5 animate-spin" aria-hidden="true" /> Loading datasets…
              </p>
            ) : datasetsError ? (
              <p role="alert" className="text-xs text-status-offline">{datasetsError}</p>
            ) : datasets.length === 0 ? (
              <EmptyState icon={Database} title="No datasets" detail="Create or upload a labelled dataset to begin evaluating." />
            ) : (
              <ul className="divide-y divide-border">
                {datasets.map((dataset) => (
                  <li key={dataset.id} className="flex items-center justify-between gap-3 py-2.5">
                    <div className="min-w-0">
                      <p className="truncate text-xs font-medium">{dataset.name}</p>
                      <p className="mt-0.5 font-mono text-[10px] text-muted-foreground">
                        {dataset.query_count} queries · {dataset.id.slice(0, 8)}
                      </p>
                    </div>
                    <div className="flex shrink-0 items-center gap-1.5">
                      <Button
                        type="button"
                        variant={selectedDatasetId === dataset.id ? "secondary" : "outline"}
                        size="sm"
                        onClick={() => setSelectedDatasetId(dataset.id)}
                      >
                        {selectedDatasetId === dataset.id ? "Selected" : "Select"}
                      </Button>
                      <Button
                        type="button"
                        variant="ghost"
                        size="sm"
                        className="size-8 p-0 text-muted-foreground hover:text-status-offline"
                        aria-label={`Delete dataset ${dataset.name}`}
                        title="Delete dataset"
                        onClick={() => {
                          setDeleteDatasetError("");
                          setDatasetToDelete(dataset);
                        }}
                      >
                        <Trash2 aria-hidden="true" />
                      </Button>
                    </div>
                  </li>
                ))}
              </ul>
            )}
          </div>
        </div>
      </section>

      <section className="mb-8">
        <SectionHeading title="Run evaluation" detail="PRECISION@K · RECALL@K · MRR" />
        <form onSubmit={runEvaluation} className="rounded-md border border-border bg-card p-4">
          <div className="flex flex-col gap-2 sm:flex-row sm:items-center">
            <label htmlFor="eval-k" className="sr-only">K</label>
            <Input
              id="eval-k"
              type="number"
              min={1}
              max={50}
              value={kValue}
              onChange={(event) => setKValue(event.currentTarget.value)}
              className="h-10 w-20 shrink-0 bg-background font-mono text-xs"
              title="K for Precision@K / Recall@K"
            />
            <Button
              type="submit"
              disabled={running || !selectedDatasetId || runBlocked}
              className="h-10 shrink-0"
              title={
                runBlocked
                  ? "Assign ground-truth labels via Relabel before running"
                  : !selectedDatasetId
                    ? "Select a dataset first"
                    : undefined
              }
            >
              {running ? <Loader2 className="animate-spin" aria-hidden="true" /> : <Gauge aria-hidden="true" />}
              {running ? "Running…" : "Run evaluation"}
            </Button>
            <Button
              type="button"
              variant="outline"
              size="sm"
              className="h-10 shrink-0"
              disabled={!selectedDatasetId}
              onClick={() => void openRelabel()}
            >
              Relabel
            </Button>
            <Button
              type="button"
              variant="outline"
              size="sm"
              className="h-10 shrink-0"
              disabled={!selectedDatasetId}
              onClick={() => void openEditQuestions()}
            >
              Edit questions
            </Button>
            <Button
              type="button"
              variant="ghost"
              size="sm"
              className="h-10 shrink-0"
              disabled={!report && !runError && runStatus === "ready"}
              onClick={clearResults}
            >
              Clear results
            </Button>
          </div>
          <div className="mt-3 flex flex-wrap items-center gap-x-4 gap-y-1 border-t border-border pt-3 font-mono text-[10px] uppercase text-muted-foreground">
            <span className="normal-case tracking-normal">
              {selectedDataset
                ? `${selectedDataset.name} · ${selectedDataset.query_count} question${selectedDataset.query_count === 1 ? "" : "s"}`
                : "No dataset selected"}
            </span>
            <span className="flex items-center gap-1.5">
              <span
                className={`size-1.5 rounded-full ${
                  runStatus === "completed"
                    ? "bg-status-online"
                    : runStatus === "failed"
                      ? "bg-status-offline"
                      : runStatus === "running"
                        ? "bg-status-info"
                        : "bg-muted-foreground"
                }`}
              />
              {runStatus === "running"
                ? "Running"
                : runStatus === "completed"
                  ? report
                    ? `Completed · ${report.query_count} quer${report.query_count === 1 ? "y" : "ies"}`
                    : "Completed"
                  : runStatus === "failed"
                    ? "Failed"
                    : "Ready"}
            </span>
          </div>
          {!selectedDatasetId && !datasetsLoading && (
            <p className="mt-2 text-xs text-muted-foreground">
              No dataset selected. Create a new dataset or select an existing one.
            </p>
          )}
          {runBlocked && (
            <p className="mt-2 text-xs text-status-offline">
              {unlabeledQueries.length} question{unlabeledQueries.length === 1 ? " has" : "s have"} no
              ground-truth labels. Evaluation is disabled — open <span className="font-medium">Relabel</span> and
              assign relevant chunks before running.
            </p>
          )}
        </form>
        {runError && <p role="alert" className="mt-2 text-xs text-status-offline">{runError}</p>}
      </section>

      {selectedDatasetId && (
        <section className="mb-8">
          <SectionHeading
            title="Collected questions"
            detail={
              datasetDetail
                ? `${datasetDetail.name} · ${datasetDetail.queries.length} QUESTION${datasetDetail.queries.length === 1 ? "" : "S"}`
                : undefined
            }
          />
          <div className="rounded-md border border-border bg-card p-4">
            {detailLoading ? (
              <p className="flex items-center gap-2 text-xs text-muted-foreground">
                <Loader2 className="size-3.5 animate-spin" aria-hidden="true" /> Loading questions…
              </p>
            ) : !datasetDetail ? (
              <p className="text-xs text-muted-foreground">Could not load dataset questions.</p>
            ) : datasetDetail.queries.length === 0 ? (
              <p className="text-xs text-muted-foreground">
                No questions yet — add queries from Retrieval Inspector or create a dataset.
              </p>
            ) : (
              <ul className="divide-y divide-border">
                {datasetDetail.queries.map((query, index) => {
                  const labeled = query.relevant_chunk_ids.length > 0;
                  return (
                    <li key={`${query.query}-${index}`} className="flex items-start justify-between gap-3 py-2.5">
                      <div className="min-w-0">
                        <p className="truncate text-xs font-medium">{query.query}</p>
                        <p className="mt-0.5 font-mono text-[10px] text-muted-foreground">
                          {labeled
                            ? `${query.relevant_chunk_ids.length} label${query.relevant_chunk_ids.length === 1 ? "" : "s"}`
                            : "no labels"}
                        </p>
                      </div>
                      <span
                        className={`shrink-0 rounded-sm border px-2 py-0.5 font-mono text-[10px] uppercase ${
                          labeled
                            ? "border-status-online/30 bg-status-online/10 text-status-online"
                            : "border-status-offline/30 bg-status-offline/10 text-status-offline"
                        }`}
                      >
                        {labeled ? "Labeled" : "Unlabeled"}
                      </span>
                    </li>
                  );
                })}
              </ul>
            )}
          </div>
        </section>
      )}

      {relabelOpen && (
        <section className="mb-8">
          <SectionHeading
            title="Relabel ground truth"
            detail={relabelDataset ? `${relabelDataset.name} · ${indexedChunks.length} INDEXED CHUNKS` : undefined}
          />
          <div className="rounded-md border border-border bg-card p-4">
            {relabelLoading ? (
              <p className="flex items-center gap-2 text-xs text-muted-foreground">
                <Loader2 className="size-3.5 animate-spin" aria-hidden="true" /> Loading indexed chunks…
              </p>
            ) : relabelError && !relabelDataset ? (
              <p role="alert" className="text-xs text-status-offline">{relabelError}</p>
            ) : relabelDataset ? (
              <div className="space-y-4">
                <Input
                  value={chunkFilter}
                  onChange={(event) => setChunkFilter(event.currentTarget.value)}
                  placeholder="Filter chunks by filename, index or text…"
                  className="h-9 bg-background font-mono text-xs"
                />
                {relabelDataset.queries.map((query, queryIndex) => {
                  const filter = chunkFilter.trim().toLowerCase();
                  const visibleChunks = filter
                    ? indexedChunks.filter(
                        (chunk) =>
                          chunk.filename.toLowerCase().includes(filter) ||
                          String(chunk.chunk_index).includes(filter) ||
                          chunk.text.toLowerCase().includes(filter) ||
                          chunk.chunk_id.toLowerCase().includes(filter),
                      )
                    : indexedChunks;
                  return (
                    <div key={`${query.query}-${queryIndex}`} className="rounded-md border border-border p-3">
                      <p className="mb-1 text-xs font-medium">{query.query}</p>
                      <p className="mb-2 font-mono text-[10px] text-muted-foreground">
                        {query.relevant_chunk_ids.length} relevant chunk{query.relevant_chunk_ids.length === 1 ? "" : "s"} selected
                      </p>
                      <div className="max-h-56 space-y-1 overflow-y-auto pr-1">
                        {visibleChunks.length === 0 ? (
                          <p className="text-xs text-muted-foreground">No indexed chunks match the filter.</p>
                        ) : (
                          visibleChunks.map((chunk) => {
                            const checked = query.relevant_chunk_ids.includes(chunk.chunk_id);
                            return (
                              <label
                                key={chunk.chunk_id}
                                className="flex cursor-pointer items-start gap-2 rounded-sm px-2 py-1.5 text-xs hover:bg-accent"
                              >
                                <input
                                  type="checkbox"
                                  checked={checked}
                                  onChange={() => toggleRelabelChunk(queryIndex, chunk.chunk_id)}
                                  className="mt-0.5"
                                />
                                <span className="min-w-0">
                                  <span className="font-medium">
                                    {chunk.filename} · chunk {chunk.chunk_index}
                                  </span>
                                  <span className="ml-2 break-all font-mono text-[10px] text-muted-foreground">
                                    {chunk.chunk_id}
                                  </span>
                                  <span className="mt-0.5 block truncate text-muted-foreground">
                                    {chunk.text.slice(0, 120)}
                                  </span>
                                </span>
                              </label>
                            );
                          })
                        )}
                      </div>
                    </div>
                  );
                })}
                {relabelError && <p role="alert" className="text-xs text-status-offline">{relabelError}</p>}
                <div className="flex items-center gap-2">
                  <Button type="button" size="sm" onClick={() => void saveRelabel()} disabled={relabelSaving}>
                    {relabelSaving ? <Loader2 className="animate-spin" aria-hidden="true" /> : <Check aria-hidden="true" />}
                    {relabelSaving ? "Saving…" : "Save labels"}
                  </Button>
                  <Button
                    type="button"
                    variant="ghost"
                    size="sm"
                    onClick={() => {
                      setRelabelOpen(false);
                      setRelabelDataset(null);
                      setRelabelError("");
                    }}
                  >
                    Cancel
                  </Button>
                </div>
              </div>
            ) : null}
          </div>
        </section>
      )}
      {editOpen && (
        <section className="mb-8">
          <SectionHeading
            title="Edit questions"
            detail={editDataset ? `${editDataset.name} · ${editRows.length} QUESTION${editRows.length === 1 ? "" : "S"}` : undefined}
          />
          <div className="rounded-md border border-border bg-card p-4">
            {editLoading ? (
              <p className="flex items-center gap-2 text-xs text-muted-foreground">
                <Loader2 className="size-3.5 animate-spin" aria-hidden="true" /> Loading dataset…
              </p>
            ) : editError && !editDataset ? (
              <p role="alert" className="text-xs text-status-offline">{editError}</p>
            ) : editDataset ? (
              <div className="space-y-3">
                <p className="text-xs text-muted-foreground">
                  Edit question text, add or remove questions, and update relevant chunk ids (comma-separated).
                  Use <span className="font-medium">Relabel</span> to pick chunks visually.
                </p>
                {editRows.map((row, index) => (
                  <div key={index} className="rounded-md border border-border p-3">
                    <div className="mb-2 flex items-start gap-2">
                      <div className="min-w-0 flex-1">
                        <label htmlFor={`edit-query-${index}`} className="mb-1 block text-[10px] font-medium uppercase text-muted-foreground">
                          Question {index + 1}
                        </label>
                        <Input
                          id={`edit-query-${index}`}
                          value={row.query}
                          onChange={(event) => updateEditRow(index, { query: event.currentTarget.value })}
                          placeholder="Evaluation question…"
                          className="h-9 bg-background text-sm"
                        />
                      </div>
                      <Button
                        type="button"
                        variant="ghost"
                        size="sm"
                        className="mt-5 shrink-0 text-muted-foreground hover:text-status-offline"
                        onClick={() => setEditRows((rows) => rows.filter((_, i) => i !== index))}
                        aria-label={`Delete question ${index + 1}`}
                      >
                        <Trash2 className="size-4" aria-hidden="true" />
                      </Button>
                    </div>
                    <label htmlFor={`edit-ids-${index}`} className="mb-1 block text-[10px] font-medium uppercase text-muted-foreground">
                      Relevant chunk ids
                    </label>
                    <Input
                      id={`edit-ids-${index}`}
                      value={row.idsText}
                      onChange={(event) => updateEditRow(index, { idsText: event.currentTarget.value })}
                      placeholder="chunk-id-1, chunk-id-2"
                      spellCheck={false}
                      className="h-9 bg-background font-mono text-xs"
                    />
                  </div>
                ))}
                <Button
                  type="button"
                  variant="outline"
                  size="sm"
                  onClick={() => setEditRows((rows) => [...rows, { query: "", idsText: "" }])}
                >
                  <Plus aria-hidden="true" />
                  Add question
                </Button>
                {editError && <p role="alert" className="text-xs text-status-offline">{editError}</p>}
                <div className="flex items-center gap-2">
                  <Button type="button" size="sm" onClick={() => void saveEditQuestions()} disabled={editSaving}>
                    {editSaving ? <Loader2 className="animate-spin" aria-hidden="true" /> : <Check aria-hidden="true" />}
                    {editSaving ? "Saving…" : "Save questions"}
                  </Button>
                  <Button
                    type="button"
                    variant="ghost"
                    size="sm"
                    onClick={() => {
                      setEditOpen(false);
                      setEditDataset(null);
                      setEditRows([]);
                      setEditError("");
                    }}
                  >
                    Cancel
                  </Button>
                </div>
              </div>
            ) : null}
          </div>
        </section>
      )}

      {report && (
        <>
          {report.warnings && report.warnings.length > 0 && (
            <section className="mb-6">
              <div className="rounded-md border border-status-offline/30 bg-status-offline/10 p-4">
                <p className="mb-1 text-xs font-medium text-status-offline">
                  Ground-truth warnings — {report.warnings.length}
                </p>
                <ul className="list-inside list-disc space-y-0.5 text-xs text-status-offline">
                  {report.warnings.map((warning, index) => (
                    <li key={index}>{warning}</li>
                  ))}
                </ul>
              </div>
            </section>
          )}
          <section className="mb-6">
            <SectionHeading
              title="Aggregate metrics"
              detail={`${report.dataset_name} · K=${report.k} · ${report.query_count} QUERIES`}
            />
            <div className="overflow-hidden rounded-md border border-border bg-card">
              <div className="overflow-x-auto">
                <table className="w-full min-w-[560px] border-collapse text-left">
                  <thead>
                    <tr className="border-b border-border bg-background">
                      {["Strategy", "Precision@K", "Recall@K", "MRR"].map((column) => (
                        <th key={column} scope="col" className="px-4 py-3 font-mono text-[10px] font-medium uppercase text-muted-foreground">
                          {column}
                        </th>
                      ))}
                    </tr>
                  </thead>
                  <tbody>
                    {report.strategies.map((strategy) => {
                      const metrics = report.aggregate[strategy];
                      return (
                        <tr key={strategy} className="border-b border-border last:border-b-0">
                          <td className="px-4 py-3 text-xs font-medium">{STRATEGY_LABELS[strategy] ?? strategy}</td>
                          <td className="px-4 py-3 font-mono text-xs">{formatScore(metrics?.precision_at_k)}</td>
                          <td className="px-4 py-3 font-mono text-xs">{formatScore(metrics?.recall_at_k)}</td>
                          <td className="px-4 py-3 font-mono text-xs">{formatScore(metrics?.mrr)}</td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>
            </div>
          </section>

          <section>
            <SectionHeading title="Per-query results" detail={`${report.per_query.length} QUERIES`} />
            <div className="space-y-4">
              {report.per_query.map((item, index) => (
                <div key={`${item.query}-${index}`} className="rounded-md border border-border bg-card p-4">
                  <p className="mb-1 text-xs font-medium">{item.query}</p>
                  <p className="mb-3 font-mono text-[10px] text-muted-foreground">
                    relevant: {item.relevant_chunk_ids.map((id) => id.slice(0, 8)).join(", ") || "—"}
                  </p>
                  {item.missing_chunk_ids && item.missing_chunk_ids.length > 0 && (
                    <p className="-mt-2 mb-3 font-mono text-[10px] text-status-offline">
                      missing from index: {item.missing_chunk_ids.join(", ")}
                    </p>
                  )}
                  <div className="overflow-x-auto">
                    <table className="w-full min-w-[640px] border-collapse text-left">
                      <thead>
                        <tr className="border-b border-border">
                          {["Strategy", "P@K", "R@K", "MRR", "Top retrieved"].map((column) => (
                            <th key={column} scope="col" className="px-3 py-2 font-mono text-[10px] font-medium uppercase text-muted-foreground">
                              {column}
                            </th>
                          ))}
                        </tr>
                      </thead>
                      <tbody>
                        {report.strategies.map((strategy) => {
                          const result = item.strategies[strategy];
                          if (!result) return null;
                          return (
                            <tr key={strategy} className="border-b border-border last:border-b-0">
                              <td className="px-3 py-2 text-xs">{STRATEGY_LABELS[strategy] ?? strategy}</td>
                              <td className="px-3 py-2 font-mono text-xs">{formatScore(result.precision_at_k)}</td>
                              <td className="px-3 py-2 font-mono text-xs">{formatScore(result.recall_at_k)}</td>
                              <td className="px-3 py-2 font-mono text-xs">{formatScore(result.mrr)}</td>
                              <td className="max-w-48 truncate px-3 py-2 font-mono text-[10px] text-muted-foreground" title={result.retrieved_chunk_ids.join(", ")}>
                                {result.retrieved_chunk_ids.slice(0, 3).map((id) => id.slice(0, 8)).join(", ") || "—"}
                              </td>
                            </tr>
                          );
                        })}
                      </tbody>
                    </table>
                  </div>
                </div>
              ))}
            </div>
          </section>
        </>
      )}

      {!report && !running && (
        <section>
          <div className="rounded-md border border-border bg-card">
            <EmptyState
              icon={Gauge}
              title="No evaluation run"
              detail="Select a dataset and run an evaluation to compare retrieval strategies."
            />
          </div>
        </section>
      )}

      <AlertDialog
        open={datasetToDelete !== null}
        onOpenChange={(open) => {
          if (!open && !deletingDataset) setDatasetToDelete(null);
        }}
      >
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>Delete dataset?</AlertDialogTitle>
            <AlertDialogDescription>
              {datasetToDelete
                ? `"${datasetToDelete.name}" and its ${datasetToDelete.query_count} labelled question${datasetToDelete.query_count === 1 ? "" : "s"} will be permanently deleted. Uploaded documents and the search index are not affected. This cannot be undone.`
                : ""}
            </AlertDialogDescription>
          </AlertDialogHeader>
          {deleteDatasetError && <p role="alert" className="text-xs text-status-offline">{deleteDatasetError}</p>}
          <AlertDialogFooter>
            <AlertDialogCancel disabled={deletingDataset}>Cancel</AlertDialogCancel>
            <AlertDialogAction
              onClick={(event) => {
                event.preventDefault();
                void confirmDeleteDataset();
              }}
              disabled={deletingDataset}
              className="bg-status-offline text-white hover:bg-status-offline/90"
            >
              {deletingDataset ? <Loader2 className="animate-spin" aria-hidden="true" /> : <Trash2 aria-hidden="true" />}
              {deletingDataset ? "Deleting…" : "Delete"}
            </AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>
    </>
  );
}

const STRATEGY_LABELS: Record<string, string> = {
  semantic: "Semantic",
  bm25: "BM25",
  hybrid: "Hybrid RRF",
  hybrid_rerank: "Hybrid + Rerank",
};

type EvalDataset = {
  id: string;
  name: string;
  query_count: number;
  created_at?: string | null;
};

type EvalReport = {
  id: string;
  dataset_id: string;
  dataset_name: string;
  k: number;
  query_count: number;
  strategies: string[];
  created_at: string;
  warnings?: string[];
  aggregate: Record<string, { precision_at_k: number; recall_at_k: number; mrr: number }>;
  per_query: {
    query: string;
    relevant_chunk_ids: string[];
    missing_chunk_ids?: string[];
    strategies: Record<
      string,
      {
        retrieved_chunk_ids: string[];
        precision_at_k: number;
        recall_at_k: number;
        mrr: number;
      }
    >;
  }[];
};

type EvalDatasetDetail = EvalDataset & {
  queries: { query: string; relevant_chunk_ids: string[] }[];
};

type IndexedChunk = {
  chunk_id: string;
  document_id: string;
  filename: string;
  file_type: string;
  chunk_index: number;
  total_chunks: number;
  text: string;
};

type RunStatus = "ready" | "running" | "completed" | "failed";
