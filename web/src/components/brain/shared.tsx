import { useCallback, useEffect, useState, type ReactNode } from 'react';

import { Button } from '@/components/ui/button';
import { Card } from '@/components/ui/card';
import { Skeleton } from '@/components/ui/skeleton';

/** Loads a list and offers reload; keeps the last good items while reloading. */
export function useList<T>(load: () => Promise<{ items: T[] }>) {
  const [items, setItems] = useState<T[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [reloadKey, setReloadKey] = useState(0);

  useEffect(() => {
    let ignore = false;
    setLoading(true);
    setError(null);
    load()
      .then((response) => {
        if (!ignore) {
          setItems(response.items);
        }
      })
      .catch((err: unknown) => {
        if (!ignore) {
          setError(err instanceof Error ? err.message : 'Could not load.');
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
    // load is a stable api function.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [reloadKey]);

  const reload = useCallback(() => setReloadKey((key) => key + 1), []);
  return { items, setItems, loading, error, reload };
}

export function ErrorBanner({ message, onDismiss }: { message: string | null; onDismiss: () => void }) {
  if (!message) {
    return null;
  }
  return (
    <div
      role="alert"
      className="mt-4 flex items-center justify-between gap-3 rounded-lg border border-destructive/25 bg-destructive/5 px-3 py-2.5 text-xs text-destructive"
    >
      <span className="min-w-0 break-words">{message}</span>
      <Button type="button" size="sm" variant="outline" onClick={onDismiss}>
        Dismiss
      </Button>
    </div>
  );
}

export function LoadError({ what, error, onRetry }: { what: string; error: string; onRetry: () => void }) {
  return (
    <Card className="mt-4 flex flex-col items-start justify-between gap-3 px-4 py-4 sm:flex-row sm:items-center">
      <p className="text-[13px] text-foreground">
        Couldn&apos;t load {what}. {error}
      </p>
      <Button type="button" variant="outline" size="sm" onClick={onRetry}>
        Retry
      </Button>
    </Card>
  );
}

export function ListSkeleton({ rows = 3 }: { rows?: number }) {
  return (
    <Card className="mt-4 divide-y divide-border overflow-hidden" aria-busy="true">
      {Array.from({ length: rows }).map((_, index) => (
        <div key={index} className="space-y-1.5 px-4 py-3.5 sm:px-5">
          <Skeleton className="h-3.5 w-40 max-w-full" />
          <Skeleton className="h-3 w-64 max-w-full" />
        </div>
      ))}
    </Card>
  );
}

export function EmptyState({
  icon,
  title,
  children,
  action,
}: {
  icon: ReactNode;
  title: string;
  children: ReactNode;
  action?: ReactNode;
}) {
  return (
    <Card className="mt-4 flex flex-col items-center justify-center px-6 py-12 text-center">
      <span className="flex size-10 items-center justify-center rounded-lg border border-border bg-background text-muted-foreground">
        {icon}
      </span>
      <h2 className="mt-4 text-sm font-semibold text-foreground">{title}</h2>
      <div className="mt-1 max-w-md text-[13px] leading-relaxed text-muted-foreground">{children}</div>
      {action && <div className="mt-5">{action}</div>}
    </Card>
  );
}
