import { useRef, useState, type FormEvent } from "react";
import { createFileRoute } from "@tanstack/react-router";
import {
  Activity,
  Check,
  Clipboard,
  Database,
  FileText,
  Gauge,
  Layers3,
  Search,
  ScanSearch,
  Server,
  Upload,
  X,
  type LucideIcon,
} from "lucide-react";

import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { API_BASE_URL } from "@/lib/api";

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
  const [selectedFiles, setSelectedFiles] = useState<File[]>([]);
  const [query, setQuery] = useState("");
  const [copied, setCopied] = useState(false);
  const fileInputRef = useRef<HTMLInputElement>(null);
  const activeItem = navigation.find((item) => item.label === activeView);

  const addFiles = (files: File[]) => {
    setSelectedFiles((current) => {
      const existing = new Set(current.map((file) => `${file.name}-${file.size}-${file.lastModified}`));
      const additions = files.filter(
        (file) => !existing.has(`${file.name}-${file.size}-${file.lastModified}`),
      );
      return [...current, ...additions];
    });
  };

  const copyApiUrl = async () => {
    try {
      await navigator.clipboard.writeText(apiUrl);
      setCopied(true);
      window.setTimeout(() => setCopied(false), 1600);
    } catch {
      setCopied(false);
    }
  };

  const handleSearch = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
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
          {activeView === "Documents" && (
            <DocumentsPage
              files={selectedFiles}
              fileInputRef={fileInputRef}
              onAddFiles={addFiles}
              onRemoveFile={(fileToRemove) =>
                setSelectedFiles((files) => files.filter((file) => file !== fileToRemove))
              }
            />
          )}
          {activeView === "Search" && <SearchPage query={query} onQueryChange={setQuery} onSubmit={handleSearch} />}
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

function DocumentsPage({
  files,
  fileInputRef,
  onAddFiles,
  onRemoveFile,
}: {
  files: File[];
  fileInputRef: React.RefObject<HTMLInputElement | null>;
  onAddFiles: (files: File[]) => void;
  onRemoveFile: (file: File) => void;
}) {
  const [fileError, setFileError] = useState("");
  const acceptedExtensions = new Set(["pdf", "docx", "txt"]);

  const handleFiles = (fileList: FileList | null) => {
    if (!fileList) return;
    const incoming = Array.from(fileList);
    const accepted = incoming.filter((file) => {
      const extension = file.name.toLowerCase().split(".").pop() ?? "";
      return acceptedExtensions.has(extension);
    });
    onAddFiles(accepted);
    setFileError(accepted.length === incoming.length ? "" : "Only PDF, DOCX, and TXT files can be selected.");
    if (fileInputRef.current) fileInputRef.current.value = "";
  };

  return (
    <>
      <PageHeading title="Documents" description="Select source files for your document collections." />
      <section className="mb-8">
        <SectionHeading title="Add documents" detail="PDF · DOCX · TXT" />
        <div className="flex flex-col items-start gap-4 rounded-md border border-dashed border-border bg-card p-5 sm:flex-row sm:items-center sm:justify-between sm:p-6">
          <div className="flex items-start gap-3">
            <div className="flex size-9 shrink-0 items-center justify-center rounded-md border border-border bg-background text-primary">
              <Upload className="size-4" aria-hidden="true" />
            </div>
            <div>
              <p className="text-sm font-medium">Choose source files</p>
              <p className="mt-1 text-xs leading-5 text-muted-foreground">
                Files stay in this browser. They are selected locally and are not uploaded.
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
        {fileError && <p role="alert" className="mt-2 text-xs text-status-offline">{fileError}</p>}
      </section>

      <section>
        <SectionHeading title="Selected files" detail={`${files.length} SELECTED · NOT UPLOADED`} />
        <div className="overflow-hidden rounded-md border border-border bg-card">
          {files.length === 0 ? (
            <EmptyState
              icon={FileText}
              title="No files selected"
              detail="Choose PDF, DOCX, or TXT files to see their local selection here."
            />
          ) : (
            <ul className="divide-y divide-border">
              {files.map((file) => (
                <li key={`${file.name}-${file.size}-${file.lastModified}`} className="grid grid-cols-[minmax(0,1fr)_auto] items-center gap-3 px-4 py-3">
                  <div className="flex min-w-0 items-center gap-3">
                    <FileText className="size-4 shrink-0 text-primary" aria-hidden="true" />
                    <div className="min-w-0">
                      <p className="truncate text-xs font-medium">{file.name}</p>
                      <p className="mt-1 font-mono text-[10px] text-muted-foreground">
                        {formatFileSize(file.size)} <span className="px-1 text-border">·</span> Selected locally
                      </p>
                    </div>
                  </div>
                  <Button
                    type="button"
                    variant="ghost"
                    size="icon"
                    aria-label={`Remove ${file.name}`}
                    title={`Remove ${file.name}`}
                    onClick={() => onRemoveFile(file)}
                    className="size-8 text-muted-foreground"
                  >
                    <X aria-hidden="true" />
                  </Button>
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

function SearchPage({
  query,
  onQueryChange,
  onSubmit,
}: {
  query: string;
  onQueryChange: (value: string) => void;
  onSubmit: (event: FormEvent<HTMLFormElement>) => void;
}) {
  return (
    <>
      <PageHeading title="Search" description="Query your indexed documents and inspect retrieved chunks." />
      <section className="mb-8">
        <SectionHeading title="Query" detail="SEMANTIC RETRIEVAL" />
        <form onSubmit={onSubmit} className="flex flex-col gap-2 rounded-md border border-border bg-card p-4 sm:flex-row">
          <label htmlFor="search-query" className="sr-only">Search query</label>
          <Input
            id="search-query"
            value={query}
            onChange={(event) => onQueryChange(event.currentTarget.value)}
            placeholder="Ask a question about your documents…"
            className="h-10 min-w-0 bg-background text-sm"
          />
          <Button type="submit" disabled title="Connect FastAPI to enable search" className="h-10 shrink-0">
            <Search aria-hidden="true" />
            Search
          </Button>
        </form>
        <p className="mt-2 text-xs text-muted-foreground">FastAPI is disconnected. Queries are not sent.</p>
      </section>
      <section>
        <SectionHeading title="Retrieved chunks" detail="NO API RESULTS" />
        <div className="rounded-md border border-border bg-card">
          <EmptyState
            icon={Search}
            title="No search results"
            detail="Search results will appear here when the FastAPI service is connected. No query has been sent."
          />
        </div>
      </section>
    </>
  );
}

function InspectorPage() {
  const columns = ["Rank", "Similarity", "Source metadata", "Reranking result"];

  return (
    <>
      <PageHeading title="Retrieval Inspector" description="Review similarity scores, source metadata, and reranking output." />
      <section>
        <SectionHeading title="Retrieved chunks" detail="WAITING FOR API DATA" />
        <div className="overflow-hidden rounded-md border border-border bg-card">
          <div className="overflow-x-auto">
            <table className="w-full min-w-[620px] border-collapse text-left">
              <thead>
                <tr className="border-b border-border bg-background">
                  {columns.map((column) => (
                    <th key={column} scope="col" className="px-4 py-3 font-mono text-[10px] font-medium uppercase text-muted-foreground">
                      {column}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                <tr>
                  <td colSpan={columns.length} className="p-0">
                    <EmptyState
                      icon={ScanSearch}
                      title="No retrieval data"
                      detail="Chunk scores, source details, and reranking results will appear when live data is available."
                    />
                  </td>
                </tr>
              </tbody>
            </table>
          </div>
        </div>
      </section>
    </>
  );
}

function EvaluationPage() {
  const metrics = ["Precision@K", "Recall@K", "MRR"];

  return (
    <>
      <PageHeading title="Evaluation" description="Retrieval quality metrics from your evaluation runs." />
      <section>
        <SectionHeading title="Evaluation metrics" detail="NO RUN DATA" />
        <div className="grid gap-3 md:grid-cols-3">
          {metrics.map((metric) => (
            <div key={metric} className="rounded-md border border-border bg-card p-4 sm:p-5">
              <p className="font-mono text-xs text-muted-foreground">{metric}</p>
              <p className="mt-5 text-3xl font-semibold text-muted-foreground">—</p>
              <p className="mt-2 text-xs text-muted-foreground">No evaluation data</p>
            </div>
          ))}
        </div>
        <div className="mt-4 flex items-start gap-3 rounded-md border border-border bg-card px-4 py-3.5">
          <Server className="mt-0.5 size-4 shrink-0 text-status-info" aria-hidden="true" />
          <p className="text-xs leading-5 text-muted-foreground">
            Metrics remain empty until real evaluation results are returned by the API.
          </p>
        </div>
      </section>
    </>
  );
}
