import { useEffect, useMemo, useState } from 'react';

import {
  Download,
  Eye,
  LoaderCircle,
  RefreshCw,
  RotateCw,
  Search,
  Trash2,
  Upload,
} from 'lucide-react';
import { useSearchParams } from 'react-router-dom';

import { ConfirmDialog } from '@/components/confirm-dialog';
import { sourceKindMeta } from '@/components/data-icons';
import { SourceDetailDialog } from '@/components/source-detail-dialog';
import { UploadDialog } from '@/components/upload-dialog';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Card } from '@/components/ui/card';
import { Input } from '@/components/ui/input';
import { Select } from '@/components/ui/select';
import { Skeleton } from '@/components/ui/skeleton';
import { api, type DataSource, type DocumentKind } from '@/lib/api';
import { formatBytes, relativeTime } from '@/lib/format';
import { cn } from '@/lib/utils';

type KindFilter = 'all' | DocumentKind;

const kindOptions: { value: DocumentKind; label: string }[] = [
  { value: 'resume', label: 'Resume' },
  { value: 'cover_letter', label: 'Cover letter' },
  { value: 'document', label: 'Document' },
  { value: 'dataset', label: 'Dataset' },
  { value: 'note', label: 'Note' },
];

const kindFilters: { value: KindFilter; label: string }[] = [{ value: 'all', label: 'All types' }, ...kindOptions];

function isDocumentKind(value: string): value is DocumentKind {
  return kindOptions.some((option) => option.value === value);
}

const POLL_MS = 3000;

function isWorking(source: DataSource): boolean {
  return source.job?.status === 'queued' || source.job?.status === 'running';
}

function JobBadge({ source }: { source: DataSource }) {
  const job = source.job;
  if (!job || job.status === 'ready') {
    return <Badge variant="success">Ready</Badge>;
  }
  if (job.status === 'queued' || job.status === 'running') {
    return (
      <Badge variant="warning">
        <LoaderCircle className="animate-spin" aria-hidden="true" />
        {job.step === 'facts' ? 'Finding facts' : 'Reading'}
      </Badge>
    );
  }
  if (job.status === 'waiting_for_key') {
    return (
      <Badge variant="outline" title="The text was read. Finding facts needs a Sarvam key on the server.">
        Needs AI key
      </Badge>
    );
  }
  return (
    <Badge variant="destructive" className="max-w-56" title={job.error ?? undefined}>
      <span className="truncate">Failed: {job.error ?? 'could not read'}</span>
    </Badge>
  );
}

export function DocumentsTab() {
  const [searchParams, setSearchParams] = useSearchParams();
  const [sources, setSources] = useState<DataSource[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [mutationError, setMutationError] = useState<string | null>(null);
  const [reloadKey, setReloadKey] = useState(0);
  const [search, setSearch] = useState('');
  const [kindFilter, setKindFilter] = useState<KindFilter>('all');
  const [uploadOpen, setUploadOpen] = useState(false);
  const [detailId, setDetailId] = useState<string | null>(null);
  const [deleteTarget, setDeleteTarget] = useState<DataSource | null>(null);
  const [deleting, setDeleting] = useState(false);
  const [rereading, setRereading] = useState<string | null>(null);
  const [changingKind, setChangingKind] = useState<string | null>(null);

  useEffect(() => {
    const uploadRequested = searchParams.get('upload') === '1';
    const requestedSource = searchParams.get('source');

    if (!uploadRequested && !requestedSource) {
      return;
    }

    if (uploadRequested) {
      setUploadOpen(true);
    }
    if (requestedSource) {
      setDetailId(requestedSource);
    }

    const next = new URLSearchParams(searchParams);
    next.delete('upload');
    next.delete('source');
    setSearchParams(next, { replace: true });
  }, [searchParams, setSearchParams]);

  useEffect(() => {
    let ignore = false;
    setLoading(true);
    setError(null);

    api
      .dataSources()
      .then((response) => {
        if (!ignore) {
          setSources(response.items);
        }
      })
      .catch((err: unknown) => {
        if (!ignore) {
          setError(err instanceof Error ? err.message : 'Could not load documents.');
        }
      })
      .finally(() => {
        if (!ignore) {
          setLoading(false);
        }
      });

    return () => {
      ignore = true;
    };
  }, [reloadKey]);

  // While any document is being read, check again every few seconds.
  const working = sources.some(isWorking);
  useEffect(() => {
    if (!working) {
      return;
    }
    const timer = window.setInterval(() => {
      api
        .dataSources()
        .then((response) => setSources(response.items))
        .catch(() => {
          // The next tick tries again.
        });
    }, POLL_MS);
    return () => window.clearInterval(timer);
  }, [working]);

  async function readAgain(source: DataSource) {
    setRereading(source.id);
    setMutationError(null);
    try {
      const updated = await api.readAgain(source.id);
      setSources((current) => current.map((item) => (item.id === updated.id ? { ...item, job: updated.job } : item)));
    } catch (err) {
      setMutationError(err instanceof Error ? err.message : 'Could not read the document again.');
    } finally {
      setRereading(null);
    }
  }

  async function changeKind(source: DataSource, kind: DocumentKind) {
    const previous = source.kind;
    setChangingKind(source.id);
    setMutationError(null);
    setSources((current) => current.map((item) => (item.id === source.id ? { ...item, kind } : item)));
    try {
      await api.setDataSourceKind(source.id, kind);
    } catch (err) {
      setSources((current) => current.map((item) => (item.id === source.id ? { ...item, kind: previous } : item)));
      setMutationError(err instanceof Error ? err.message : 'Could not change the document type.');
    } finally {
      setChangingKind(null);
    }
  }

  const filtered = useMemo(() => {
    const query = search.trim().toLowerCase();

    return sources.filter((source) => {
      const matchesKind = kindFilter === 'all' || source.kind === kindFilter;
      const matchesQuery =
        !query ||
        source.name.toLowerCase().includes(query) ||
        source.original_filename.toLowerCase().includes(query);
      return matchesKind && matchesQuery;
    });
  }, [kindFilter, search, sources]);

  function handleUploaded() {
    setUploadOpen(false);
    setSearch('');
    setKindFilter('all');
    setReloadKey((key) => key + 1);
  }

  async function handleDelete() {
    if (!deleteTarget) {
      return;
    }

    setDeleting(true);
    setMutationError(null);

    try {
      await api.deleteDataSource(deleteTarget.id);
      if (detailId === deleteTarget.id) {
        setDetailId(null);
      }
      setDeleteTarget(null);
      setReloadKey((key) => key + 1);
    } catch (err) {
      setDeleteTarget(null);
      setMutationError(err instanceof Error ? err.message : 'Could not delete the document.');
    } finally {
      setDeleting(false);
    }
  }

  function clearFilters() {
    setSearch('');
    setKindFilter('all');
  }

  return (
    <div>
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div className="flex flex-1 flex-wrap items-center gap-2">
          <div className="relative w-full sm:w-64">
            <Search
              className="pointer-events-none absolute left-2.5 top-1/2 size-3.5 -translate-y-1/2 text-muted-foreground"
              aria-hidden="true"
            />
            <Input
              value={search}
              onChange={(event) => setSearch(event.target.value)}
              placeholder="Search documents…"
              aria-label="Search documents"
              className="pl-8"
            />
          </div>
          <Select
            value={kindFilter}
            onChange={(event) => setKindFilter(event.target.value as KindFilter)}
            aria-label="Filter by type"
            className="w-36"
          >
            {kindFilters.map((option) => (
              <option key={option.value} value={option.value}>
                {option.label}
              </option>
            ))}
          </Select>
          <p className="text-xs text-muted-foreground">
            {filtered.length} of {sources.length} document{sources.length === 1 ? '' : 's'}
          </p>
        </div>
        <div className="flex items-center gap-2">
          <Button
            type="button"
            variant="outline"
            size="icon"
            onClick={() => setReloadKey((key) => key + 1)}
            aria-label="Refresh documents"
            title="Refresh"
          >
            <RefreshCw className={cn(loading && 'animate-spin')} aria-hidden="true" />
          </Button>
          <Button type="button" onClick={() => setUploadOpen(true)}>
            <Upload aria-hidden="true" />
            Upload document
          </Button>
        </div>
      </div>

      {sources.length > 0 && (
        <p className="mt-3 text-xs text-muted-foreground">
          Set a document&apos;s type to Resume or Cover letter and the extension can attach it to job
          applications. You pick which one in the extension.
        </p>
      )}

      {mutationError && (
        <div
          role="alert"
          className="mt-4 flex items-center justify-between gap-3 rounded-lg border border-destructive/25 bg-destructive/5 px-3 py-2.5 text-xs text-destructive"
        >
          <span>{mutationError}</span>
          <Button type="button" size="sm" variant="outline" onClick={() => setMutationError(null)}>
            Dismiss
          </Button>
        </div>
      )}

      {error && !loading && (
        <Card className="mt-4 flex flex-col items-start justify-between gap-3 px-4 py-4 sm:flex-row sm:items-center">
          <p className="text-[13px] text-foreground">Couldn&apos;t load documents. {error}</p>
          <Button
            type="button"
            variant="outline"
            size="sm"
            onClick={() => setReloadKey((key) => key + 1)}
          >
            Retry
          </Button>
        </Card>
      )}

      {!error && loading && sources.length === 0 && (
        <Card className="mt-4 divide-y divide-border overflow-hidden">
          {Array.from({ length: 3 }).map((_, index) => (
            <div key={index} className="flex items-center gap-3 px-4 py-3.5 sm:px-5">
              <Skeleton className="size-9 shrink-0" />
              <div className="min-w-0 flex-1 space-y-1.5">
                <Skeleton className="h-3.5 w-48 max-w-full" />
                <Skeleton className="h-3 w-32" />
              </div>
              <Skeleton className="h-5 w-14" />
            </div>
          ))}
        </Card>
      )}

      {!loading && !error && sources.length === 0 && (
        <Card className="mt-4 flex flex-col items-center justify-center px-6 py-14 text-center">
          <span className="flex size-10 items-center justify-center rounded-lg border border-border bg-background text-muted-foreground">
            <Upload className="size-4" aria-hidden="true" />
          </span>
          <h2 className="mt-4 text-sm font-semibold text-foreground">No documents yet</h2>
          <p className="mt-1 max-w-sm text-[13px] leading-relaxed text-muted-foreground">
            Upload a resume, payslip, offer letter, portfolio or notes. Auto Form reads them and
            pulls out facts you can check, so forms can be filled from them.
          </p>
          <Button type="button" className="mt-5" onClick={() => setUploadOpen(true)}>
            <Upload aria-hidden="true" />
            Upload document
          </Button>
        </Card>
      )}

      {!error && !loading && sources.length > 0 && filtered.length === 0 && (
        <Card className="mt-4 flex flex-col items-center justify-center px-6 py-10 text-center">
          <h2 className="text-sm font-medium text-foreground">No documents match your filters</h2>
          <p className="mt-1 text-xs text-muted-foreground">
            Try a different search term or type.
          </p>
          <Button type="button" variant="outline" size="sm" className="mt-4" onClick={clearFilters}>
            Clear filters
          </Button>
        </Card>
      )}

      {filtered.length > 0 && (
        <Card className="mt-4 divide-y divide-border overflow-hidden">
          {filtered.map((source) => {
            const meta = sourceKindMeta(source.kind);
            return (
              <div
                key={source.id}
                className="flex flex-col gap-3 px-4 py-3.5 sm:flex-row sm:items-center sm:px-5"
              >
                <div className="flex min-w-0 flex-1 items-center gap-3">
                  <span className="flex size-9 shrink-0 items-center justify-center rounded-lg border border-border bg-background text-muted-foreground">
                    <meta.icon className="size-4" aria-hidden="true" />
                  </span>
                  <div className="min-w-0">
                    <button
                      type="button"
                      onClick={() => setDetailId(source.id)}
                      className="block max-w-full truncate rounded-sm text-left text-[13px] font-medium text-foreground outline-none hover:underline focus-visible:ring-2 focus-visible:ring-ring/50"
                    >
                      {source.name}
                    </button>
                    <div className="mt-0.5 flex flex-wrap items-center gap-x-1.5 text-xs text-muted-foreground">
                      <span>{formatBytes(source.size_bytes)}</span>
                      <span aria-hidden="true">·</span>
                      <span>{relativeTime(source.created_at)}</span>
                    </div>
                  </div>
                </div>

                <div className="flex flex-wrap items-center gap-1 pl-12 sm:pl-0">
                  <Select
                    value={isDocumentKind(source.kind) ? source.kind : 'document'}
                    onChange={(event) => void changeKind(source, event.target.value as DocumentKind)}
                    disabled={changingKind === source.id}
                    aria-label={`Type of ${source.name}`}
                    title="Type"
                    className="mr-1 h-8 w-32 sm:text-xs"
                  >
                    {kindOptions.map((option) => (
                      <option key={option.value} value={option.value}>
                        {option.label}
                      </option>
                    ))}
                  </Select>
                  <span className="mr-1.5 flex min-w-0 items-center">
                    <JobBadge source={source} />
                  </span>
                  <Button
                    type="button"
                    variant="ghost"
                    size="icon-sm"
                    onClick={() => void readAgain(source)}
                    disabled={rereading === source.id || isWorking(source)}
                    aria-label={`${source.job?.status === 'failed' ? 'Retry' : 'Read again'}: ${source.name}`}
                    title={source.job?.status === 'failed' ? 'Retry' : 'Read again'}
                  >
                    <RotateCw className={cn(rereading === source.id && 'animate-spin')} aria-hidden="true" />
                  </Button>
                  <Button
                    type="button"
                    variant="ghost"
                    size="icon-sm"
                    onClick={() => setDetailId(source.id)}
                    aria-label={`View ${source.name}`}
                    title="View"
                  >
                    <Eye aria-hidden="true" />
                  </Button>
                  <Button asChild variant="ghost" size="icon-sm">
                    <a
                      href={api.downloadUrl(source.id)}
                      aria-label={`Download ${source.name}`}
                      title="Download"
                    >
                      <Download aria-hidden="true" />
                    </a>
                  </Button>
                  <Button
                    type="button"
                    variant="ghost"
                    size="icon-sm"
                    onClick={() => setDeleteTarget(source)}
                    aria-label={`Delete ${source.name}`}
                    title="Delete"
                    className="hover:text-destructive"
                  >
                    <Trash2 aria-hidden="true" />
                  </Button>
                </div>
              </div>
            );
          })}
        </Card>
      )}

      <UploadDialog
        open={uploadOpen}
        onClose={() => setUploadOpen(false)}
        onUploaded={handleUploaded}
      />

      <SourceDetailDialog sourceId={detailId} onClose={() => setDetailId(null)} />

      <ConfirmDialog
        open={Boolean(deleteTarget)}
        onClose={() => {
          if (!deleting) {
            setDeleteTarget(null);
          }
        }}
        onConfirm={handleDelete}
        title="Delete document"
        description={
          deleteTarget
            ? `"${deleteTarget.name}", its stored file and the facts read from it will be removed. Facts you confirmed or edited are kept. This cannot be undone.`
            : ''
        }
        busy={deleting}
      />
    </div>
  );
}
