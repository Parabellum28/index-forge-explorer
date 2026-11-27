import { useEffect, useRef, useState, type FormEvent } from "react";
import { createFileRoute } from "@tanstack/react-router";
import {
  Activity,
  Check,
  Clipboard,
  Database,
  FileText,
  Gauge,
  Layers3,
  Loader2,
  Search,
  ScanSearch,
  Upload,
  X,
  type LucideIcon,
} from "lucide-react";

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

type DashboardView = "Overview" | "Documents" | "Search" | "Retrieval Inspector" | "Evaluation";

const navigation: { label: DashboardView; icon: LucideIcon }[] = [
  { label: "Overview", icon: Activity },
  { label: "Documents", icon: FileText },
  { label: "Search", icon: Search },
  { label: "Retrieval Inspector", icon: ScanSearch },
  { label: "Evaluation", icon: Gauge },
];

function Dashboard() {
  const [activeView, setActiveView] = useState<DashboardView>("Overview");
  const [apiUrl, setApiUrl] = useState(API_BASE_URL);
  const [copied, setCopied] = useState(false);
  const activeItem = navigation.find((item) => item.label === activeView);

  const copyApiUrl = async () => {
    try {
      await navigator.clipboard.writeText(apiUrl);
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
            <span className="size-1.5 rounded-full bg-status-offline" />
            API disconnected
          </div>
          <p className="mt-2 truncate font-mono text-[10px] text-muted-foreground">{apiUrl}</p>
        </div>
      </aside>

      <main className="min-w-0 flex-1">
        <header className="flex min-h-14 items-center justify-between gap-3 border-b border-border px-4 sm:px-6 lg:px-8">
          <div className="flex min-w-0 items-center gap-2 text-xs">
            <span className="shrink-0 text-muted-foreground">IndexForge</span>
            <span className="text-border">/</span>
            <span className="truncate font-medium">{activeView}</span>
          </div>
          <div className="flex shrink-0 items-center gap-2 rounded-sm border border-border px-2.5 py-1.5 font-mono text-[10px] text-muted-foreground">
            <span className="size-1.5 rounded-full bg-status-offline" />
            <span>DISCONNECTED</span>
          </div>
        </header>

        <div className="mx-auto max-w-6xl px-4 py-7 sm:px-6 sm:py-9 lg:px-8">
          {activeView === "Overview" && <OverviewPage apiUrl={apiUrl} onApiUrlChange={setApiUrl} onCopy={copyApiUrl} copied={copied} />}
          {activeView === "Documents" && <DocumentsPage />}
          {activeView === "Search" && <SearchPage />}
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

function SectionHeading({ title, detail }: { title: string; detail?: string }) {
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
  apiUrl,
  onApiUrlChange,
  onCopy,
  copied,
}: {
  apiUrl: string;
  onApiUrlChange: (value: string) => void;
  onCopy: () => void;
  copied: boolean;
}) {
  return (
    <>
      <PageHeading title="Overview" description="System status and document collections." />

      <section className="mb-8">
        <SectionHeading title="System status" detail="LIVE DATA UNAVAILABLE" />
        <div className="grid gap-3 sm:grid-cols-3">
          <StatusCell label="API connection" value="Not connected" kind="offline" />
          <StatusCell label="Service health" value="Unavailable" />
          <StatusCell label="Last sync" value="—" />
        </div>
      </section>

      <section className="mb-8">
        <SectionHeading title="FastAPI endpoint" detail="LOCAL CONFIGURATION" />
        <div className="rounded-md border border-border bg-card p-4 sm:p-5">
          <label htmlFor="api-url" className="mb-2 block text-xs font-medium">Base URL</label>
          <div className="flex flex-col gap-2 sm:flex-row">
            <Input
              id="api-url"
              type="url"
              value={apiUrl}
              onChange={(event) => onApiUrlChange(event.currentTarget.value)}
              spellCheck={false}
              className="h-9 min-w-0 bg-background font-mono text-xs"
            />
            <Button type="button" variant="outline" size="sm" onClick={onCopy} className="shrink-0">
              {copied ? <Check aria-hidden="true" /> : <Clipboard aria-hidden="true" />}
              {copied ? "Copied" : "Copy URL"}
            </Button>
          </div>
          <p className="mt-2 text-xs leading-5 text-muted-foreground">
            Requests are not sent in this frontend-only build. Connect your FastAPI service to load live data.
          </p>
        </div>
      </section>

      <section>
        <SectionHeading title="Document collections" detail="WAITING FOR API" />
        <div className="rounded-md border border-border bg-card">
          <EmptyState
            icon={Database}
            title="No collections available"
            detail="Collections will appear here when live API data is connected."
          />
        </div>
      </section>
    </>
  );
}

function StatusCell({ label, value, kind }: { label: string; value: string; kind?: "offline" }) {
  return (
    <div className="rounded-md border border-border bg-card px-4 py-3.5">
      <p className="text-xs text-muted-foreground">{label}</p>
      <div className="mt-2 flex items-center gap-2">
        {kind === "offline" && <span className="size-1.5 rounded-full bg-status-offline" />}
        <p className={`text-sm font-medium ${kind === "offline" ? "text-status-offline" : "text-foreground"}`}>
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
                </li>
              ))}
            </ul>
          )}
        </div>
      </section>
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

function InspectorPage() {
  const [query, setQuery] = useState("");
  const [topK, setTopK] = useState("5");
  const [rerank, setRerank] = useState(true);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [report, setReport] = useState<InspectReport | null>(null);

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
                    <td className="max-w-56 px-4 py-3">
                      <p className="truncate text-xs text-muted-foreground" title={item.text}>{item.text}</p>
                      <p className="mt-0.5 truncate font-mono text-[10px] text-muted-foreground" title={item.chunk_id}>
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
  const [runError, setRunError] = useState("");
  const [report, setReport] = useState<EvalReport | null>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);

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
    if (running || !selectedDatasetId) return;
    const parsedK = Number.parseInt(kValue, 10);
    const k = Number.isFinite(parsedK) ? Math.min(50, Math.max(1, parsedK)) : 5;
    setRunning(true);
    setRunError("");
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
      setReport((await response.json()) as EvalReport);
    } catch (err) {
      setReport(null);
      setRunError(err instanceof Error ? err.message : "Evaluation run failed.");
    } finally {
      setRunning(false);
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
                    <Button
                      type="button"
                      variant={selectedDatasetId === dataset.id ? "secondary" : "outline"}
                      size="sm"
                      className="shrink-0"
                      onClick={() => setSelectedDatasetId(dataset.id)}
                    >
                      {selectedDatasetId === dataset.id ? "Selected" : "Select"}
                    </Button>
                  </li>
                ))}
              </ul>
            )}
          </div>
        </div>
      </section>

      <section className="mb-8">
        <SectionHeading title="Run evaluation" detail="PRECISION@K · RECALL@K · MRR" />
        <form onSubmit={runEvaluation} className="flex flex-col gap-2 rounded-md border border-border bg-card p-4 sm:flex-row sm:items-center">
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
          <Button type="submit" disabled={running || !selectedDatasetId} className="h-10 shrink-0">
            {running ? <Loader2 className="animate-spin" aria-hidden="true" /> : <Gauge aria-hidden="true" />}
            {running ? "Running…" : "Run evaluation"}
          </Button>
          {!selectedDatasetId && !datasetsLoading && (
            <p className="text-xs text-muted-foreground">Select a dataset first.</p>
          )}
        </form>
        {runError && <p role="alert" className="mt-2 text-xs text-status-offline">{runError}</p>}
      </section>

      {report && (
        <>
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
                    relevant: {item.relevant_chunk_ids.map((id) => id.slice(0, 8)).join(", ")}
                  </p>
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
  aggregate: Record<string, { precision_at_k: number; recall_at_k: number; mrr: number }>;
  per_query: {
    query: string;
    relevant_chunk_ids: string[];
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
