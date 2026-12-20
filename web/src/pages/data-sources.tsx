import { useEffect, useMemo, useState } from 'react';

import {
  Download,
  Eye,
  RefreshCw,
  Search,
  Trash2,
  Upload,
} from 'lucide-react';
import { useSearchParams } from 'react-router-dom';

import { ConfirmDialog } from '@/components/confirm-dialog';
import { sourceKindMeta } from '@/components/data-icons';
import { PageHeader } from '@/components/page-header';
import { SourceDetailDialog } from '@/components/source-detail-dialog';
import { UploadDialog } from '@/components/upload-dialog';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Card } from '@/components/ui/card';
import { Input } from '@/components/ui/input';
import { Select } from '@/components/ui/select';
import { Skeleton } from '@/components/ui/skeleton';
import { api, type DataSource } from '@/lib/api';
import { formatBytes, relativeTime } from '@/lib/format';
import { cn } from '@/lib/utils';

type KindFilter = 'all' | 'resume' | 'document' | 'dataset' | 'note';

const kindFilters: { value: KindFilter; label: string }[] = [
  { value: 'all', label: 'All types' },
  { value: 'resume', label: 'Resume' },
  { value: 'document', label: 'Document' },
  { value: 'dataset', label: 'Dataset' },
  { value: 'note', label: 'Note' },
];

export function DataSourcesPage() {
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
          setError(err instanceof Error ? err.message : 'Could not load data sources.');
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
      setMutationError(err instanceof Error ? err.message : 'Could not delete the data source.');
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
      <PageHeader
        title="Data sources"
        description="Upload and manage the documents, notes, and datasets Auto Form can use as context about you."
        actions={
          <>
            <Button
              type="button"
              variant="outline"
              size="icon"
              onClick={() => setReloadKey((key) => key + 1)}
              aria-label="Refresh data sources"
              title="Refresh"
              className="hidden sm:inline-flex"
            >
              <RefreshCw className={cn(loading && 'animate-spin')} aria-hidden="true" />
            </Button>
            <Button type="button" onClick={() => setUploadOpen(true)}>
              <Upload aria-hidden="true" />
              <span className="hidden sm:inline">Upload data source</span>
              <span className="sm:hidden">Upload</span>
            </Button>
          </>
        }
        filters={
          <>
            <div className="flex flex-1 flex-wrap items-center gap-2">
              <div className="relative w-full sm:w-64">
                <Search
                  className="pointer-events-none absolute left-2.5 top-1/2 size-3.5 -translate-y-1/2 text-muted-foreground"
                  aria-hidden="true"
                />
                <Input
                  value={search}
                  onChange={(event) => setSearch(event.target.value)}
                  placeholder="Search sources…"
                  aria-label="Search data sources"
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
            </div>
            <p className="shrink-0 text-xs text-muted-foreground">
              {filtered.length} of {sources.length} source{sources.length === 1 ? '' : 's'}
            </p>
          </>
        }
      />

      {mutationError && (
        <div
          role="alert"
          className="mb-4 flex items-center justify-between gap-3 rounded-lg border border-destructive/25 bg-destructive/5 px-3 py-2.5 text-xs text-destructive"
        >
          <span>{mutationError}</span>
          <Button type="button" size="sm" variant="outline" onClick={() => setMutationError(null)}>
            Dismiss
          </Button>
        </div>
      )}

      {error && !loading && (
        <Card className="mt-4 flex flex-col items-start justify-between gap-3 px-4 py-4 sm:flex-row sm:items-center">
          <p className="text-[13px] text-foreground">Couldn&apos;t load data sources. {error}</p>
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
          <h2 className="mt-4 text-sm font-semibold text-foreground">No data sources yet</h2>
          <p className="mt-1 max-w-sm text-[13px] leading-relaxed text-muted-foreground">
            Upload a resume, document, note, or dataset. Files are stored locally and their text
            is extracted for preview.
          </p>
          <Button type="button" className="mt-5" onClick={() => setUploadOpen(true)}>
            <Upload aria-hidden="true" />
            Upload data source
          </Button>
        </Card>
      )}

      {!error && !loading && sources.length > 0 && filtered.length === 0 && (
        <Card className="mt-4 flex flex-col items-center justify-center px-6 py-10 text-center">
          <h2 className="text-sm font-medium text-foreground">No sources match your filters</h2>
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
                      <span>{meta.label}</span>
                      <span aria-hidden="true">·</span>
                      <span>{formatBytes(source.size_bytes)}</span>
                      <span aria-hidden="true">·</span>
                      <span>{relativeTime(source.created_at)}</span>
                    </div>
                  </div>
                </div>

                <div className="flex items-center gap-1 pl-12 sm:pl-0">
                  <Badge variant={source.status === 'ready' ? 'success' : 'warning'} className="mr-1.5">
                    {source.status === 'ready' ? 'Ready' : source.status}
                  </Badge>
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
        title="Delete data source"
        description={
          deleteTarget
            ? `"${deleteTarget.name}" and its stored file will be removed from your workspace. This cannot be undone.`
            : ''
        }
        busy={deleting}
      />
    </div>
  );
}
