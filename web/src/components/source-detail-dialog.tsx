import { useEffect, useState } from 'react';

import { Download } from 'lucide-react';

import { sourceKindMeta } from '@/components/data-icons';
import { Modal } from '@/components/modal';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Skeleton } from '@/components/ui/skeleton';
import { api, type DataSourceDetail } from '@/lib/api';
import { formatBytes, formatDateTime } from '@/lib/format';

type SourceDetailDialogProps = {
  sourceId: string | null;
  onClose: () => void;
};

export function SourceDetailDialog({ sourceId, onClose }: SourceDetailDialogProps) {
  const [detail, setDetail] = useState<DataSourceDetail | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [reloadKey, setReloadKey] = useState(0);

  useEffect(() => {
    if (!sourceId) {
      setDetail(null);
      setError(null);
      return;
    }

    let ignore = false;
    setLoading(true);
    setError(null);

    api
      .dataSource(sourceId)
      .then((response) => {
        if (!ignore) {
          setDetail(response);
        }
      })
      .catch((err: unknown) => {
        if (!ignore) {
          setError(err instanceof Error ? err.message : 'Could not load this data source.');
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
  }, [sourceId, reloadKey]);

  const kind = detail ? sourceKindMeta(detail.kind) : null;
  const previewTruncated = detail ? detail.char_count > detail.preview_text.length : false;

  return (
    <Modal
      open={Boolean(sourceId)}
      onClose={onClose}
      title={detail?.name ?? 'Data source'}
      description={
        detail && kind
          ? `${kind.label} · ${formatBytes(detail.size_bytes)} · uploaded ${formatDateTime(detail.created_at)}`
          : undefined
      }
      footer={
        <>
          {detail && (
            <Button asChild variant="outline">
              <a href={api.downloadUrl(detail.id)}>
                <Download aria-hidden="true" />
                Download
              </a>
            </Button>
          )}
          <Button type="button" onClick={onClose}>
            Close
          </Button>
        </>
      }
    >
      {loading && !detail && (
        <div className="space-y-4">
          <div className="grid grid-cols-2 gap-4">
            <Skeleton className="h-10 w-full" />
            <Skeleton className="h-10 w-full" />
            <Skeleton className="h-10 w-full" />
            <Skeleton className="h-10 w-full" />
          </div>
          <Skeleton className="h-40 w-full" />
        </div>
      )}

      {error && !detail && (
        <div className="flex items-center justify-between gap-3 rounded-lg border border-destructive/25 bg-destructive/5 px-3 py-2.5 text-xs text-destructive">
          <span>{error}</span>
          <Button
            type="button"
            size="sm"
            variant="outline"
            onClick={() => setReloadKey((key) => key + 1)}
          >
            Retry
          </Button>
        </div>
      )}

      {detail && (
        <div className="space-y-5">
          <dl className="grid grid-cols-2 gap-x-4 gap-y-3 text-[13px]">
            <div className="min-w-0">
              <dt className="text-xs text-muted-foreground">Original file</dt>
              <dd className="mt-0.5 truncate font-medium text-foreground">
                {detail.original_filename}
              </dd>
            </div>
            <div className="min-w-0">
              <dt className="text-xs text-muted-foreground">Status</dt>
              <dd className="mt-0.5">
                <Badge variant={detail.status === 'ready' ? 'success' : 'warning'}>
                  {detail.status === 'ready' ? 'Ready' : detail.status}
                </Badge>
              </dd>
            </div>
            <div>
              <dt className="text-xs text-muted-foreground">File type</dt>
              <dd className="mt-0.5 font-medium text-foreground">
                {detail.extension.replace('.', '').toUpperCase()}
              </dd>
            </div>
            <div>
              <dt className="text-xs text-muted-foreground">Extracted text</dt>
              <dd className="mt-0.5 font-medium text-foreground">
                {detail.char_count.toLocaleString()} characters
              </dd>
            </div>
          </dl>

          {detail.linked_fields.length > 0 && (
            <div>
              <h3 className="text-xs font-medium text-muted-foreground">Linked profile fields</h3>
              <div className="mt-2 flex flex-wrap gap-1.5">
                {detail.linked_fields.map((label) => (
                  <Badge key={label} variant="outline">
                    {label}
                  </Badge>
                ))}
              </div>
            </div>
          )}

          <div>
            <div className="flex items-center justify-between gap-3">
              <h3 className="text-xs font-medium text-muted-foreground">Extracted text</h3>
              {previewTruncated && (
                <span className="text-[11px] text-muted-foreground">
                  Showing the first {detail.preview_text.length.toLocaleString()} characters
                </span>
              )}
            </div>
            <pre className="mt-2 max-h-64 overflow-auto whitespace-pre-wrap break-words rounded-lg border border-border bg-background p-3 font-mono text-xs leading-relaxed text-foreground/90">
              {detail.preview_text || 'No readable text could be extracted from this file.'}
            </pre>
          </div>
        </div>
      )}
    </Modal>
  );
}
