import { useEffect, useMemo, useState } from 'react';

import { RefreshCw } from 'lucide-react';

import {
  activityCategory,
  activityMeta,
  activityToneClasses,
  type ActivityCategory,
} from '@/components/data-icons';
import { PageHeader } from '@/components/page-header';
import { Button } from '@/components/ui/button';
import { Card } from '@/components/ui/card';
import { Skeleton } from '@/components/ui/skeleton';
import { api, type ActivityEvent } from '@/lib/api';
import { formatDateTime, relativeTime } from '@/lib/format';
import { cn } from '@/lib/utils';

type Filter = 'all' | ActivityCategory;

const filters: { value: Filter; label: string }[] = [
  { value: 'all', label: 'All' },
  { value: 'sources', label: 'Data sources' },
  { value: 'categories', label: 'Categories' },
  { value: 'profile', label: 'Profile' },
  { value: 'fills', label: 'Form fills' },
  { value: 'system', label: 'Workspace' },
];

export function ActivityPage() {
  const [events, setEvents] = useState<ActivityEvent[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [reloadKey, setReloadKey] = useState(0);
  const [filter, setFilter] = useState<Filter>('all');

  useEffect(() => {
    let ignore = false;
    setLoading(true);
    setError(null);

    api
      .activity(100)
      .then((response) => {
        if (!ignore) {
          setEvents(response.items);
        }
      })
      .catch((err: unknown) => {
        if (!ignore) {
          setError(err instanceof Error ? err.message : 'Could not load activity.');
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

  const filtered = useMemo(
    () =>
      filter === 'all'
        ? events
        : events.filter((event) => activityCategory(event.event_type) === filter),
    [events, filter],
  );

  return (
    <div>
      <PageHeader
        title="Activity"
        description="A timeline of uploads, profile edits, and form fills handled by your workspace."
        actions={
          <Button
            type="button"
            variant="outline"
            size="icon"
            onClick={() => setReloadKey((key) => key + 1)}
            aria-label="Refresh activity"
            title="Refresh"
          >
            <RefreshCw className={cn(loading && 'animate-spin')} aria-hidden="true" />
          </Button>
        }
        filters={
          <>
            <div
              className="flex w-fit max-w-full flex-wrap items-center gap-0.5 rounded-lg border border-border bg-card p-1"
              role="tablist"
              aria-label="Filter activity"
            >
              {filters.map((option) => (
                <button
                  key={option.value}
                  type="button"
                  role="tab"
                  aria-selected={filter === option.value}
                  onClick={() => setFilter(option.value)}
                  className={cn(
                    'rounded-md px-2.5 py-1.5 text-xs font-medium transition-colors',
                    filter === option.value
                      ? 'bg-secondary text-foreground'
                      : 'text-muted-foreground hover:text-foreground',
                  )}
                >
                  {option.label}
                </button>
              ))}
            </div>
            <p className="shrink-0 text-xs text-muted-foreground">
              {filtered.length} event{filtered.length === 1 ? '' : 's'}
            </p>
          </>
        }
      />

      {error && !loading && (
        <Card className="mt-4 flex flex-col items-start justify-between gap-3 px-4 py-4 sm:flex-row sm:items-center">
          <p className="text-[13px] text-foreground">Couldn&apos;t load activity. {error}</p>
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

      {!error && loading && events.length === 0 && (
        <Card className="mt-4 divide-y divide-border overflow-hidden">
          {Array.from({ length: 5 }).map((_, index) => (
            <div key={index} className="flex items-start gap-3 px-4 py-3.5 sm:px-5">
              <Skeleton className="size-8 shrink-0" />
              <div className="min-w-0 flex-1 space-y-1.5">
                <Skeleton className="h-3.5 w-40" />
                <Skeleton className="h-3 w-64 max-w-full" />
              </div>
            </div>
          ))}
        </Card>
      )}

      {!error && !loading && events.length === 0 && (
        <Card className="mt-4 px-6 py-12 text-center">
          <p className="text-sm font-medium text-foreground">No activity yet</p>
          <p className="mt-1 text-xs text-muted-foreground">
            Uploads, profile edits, and form fills will appear here.
          </p>
        </Card>
      )}

      {!error && !loading && events.length > 0 && filtered.length === 0 && (
        <Card className="mt-4 px-6 py-10 text-center">
          <p className="text-sm font-medium text-foreground">No activity in this category</p>
          <p className="mt-1 text-xs text-muted-foreground">Choose another filter to see more.</p>
        </Card>
      )}

      {filtered.length > 0 && (
        <Card className="mt-4 divide-y divide-border overflow-hidden">
          {filtered.map((event) => {
            const meta = activityMeta(event.event_type);
            return (
              <div key={event.id} className="flex items-start gap-3 px-4 py-3.5 sm:px-5">
                <span
                  className={cn(
                    'mt-0.5 flex size-8 shrink-0 items-center justify-center rounded-lg',
                    activityToneClasses[meta.tone],
                  )}
                >
                  <meta.icon className="size-4" aria-hidden="true" />
                </span>
                <div className="min-w-0 flex-1">
                  <div className="flex flex-wrap items-baseline justify-between gap-x-3 gap-y-0.5">
                    <p className="text-[13px] font-medium text-foreground">{event.title}</p>
                    <time
                      dateTime={event.created_at}
                      title={formatDateTime(event.created_at)}
                      className="shrink-0 text-[11px] text-muted-foreground"
                    >
                      {relativeTime(event.created_at)}
                    </time>
                  </div>
                  <p className="mt-0.5 text-xs leading-relaxed text-muted-foreground">
                    {event.description}
                    {event.username && ` · ${event.username}`}
                  </p>
                </div>
              </div>
            );
          })}
        </Card>
      )}
    </div>
  );
}
