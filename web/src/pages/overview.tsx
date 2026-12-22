import { useEffect, useState } from 'react';

import {
  Activity,
  ArrowRight,
  ClipboardCheck,
  Database,
  FolderKanban,
  RefreshCw,
  Upload,
  UserRound,
  type LucideIcon,
} from 'lucide-react';
import { Link } from 'react-router-dom';

import { activityMeta, activityToneClasses, sourceKindMeta } from '@/components/data-icons';
import { PageHeader } from '@/components/page-header';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Card } from '@/components/ui/card';
import { Skeleton } from '@/components/ui/skeleton';
import { api, type OverviewResponse } from '@/lib/api';
import { formatBytes, relativeTime } from '@/lib/format';
import { cn } from '@/lib/utils';

type StatCard = {
  label: string;
  value: string;
  note: string;
  icon: LucideIcon;
};

export function OverviewPage() {
  const [data, setData] = useState<OverviewResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [reloadKey, setReloadKey] = useState(0);

  useEffect(() => {
    let ignore = false;
    setLoading(true);
    setError(null);

    api
      .overview()
      .then((response) => {
        if (!ignore) {
          setData(response);
        }
      })
      .catch((err: unknown) => {
        if (!ignore) {
          setError(err instanceof Error ? err.message : 'Could not load overview.');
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

  const stats: StatCard[] = data
    ? [
        {
          label: 'Documents',
          value: String(data.stats.data_sources),
          note: 'Stored files',
          icon: Database,
        },
        {
          label: 'Categories',
          value: String(data.stats.categories),
          note: 'Purpose sets',
          icon: FolderKanban,
        },
        {
          label: 'Profile fields',
          value: `${data.stats.profile_filled}/${data.stats.profile_total}`,
          note: 'Completed',
          icon: UserRound,
        },
        {
          label: 'Form fills',
          value: String(data.stats.fill_requests),
          note: 'Handled by API',
          icon: ClipboardCheck,
        },
        {
          label: 'Activity events',
          value: String(data.stats.activity_events),
          note: 'Tracked',
          icon: Activity,
        },
      ]
    : [];

  return (
    <div>
      <PageHeader
        title="Overview"
        description="Your data sources, profile readiness, and form-filling activity in one place."
        actions={
          <>
            <Button
              type="button"
              variant="outline"
              size="icon"
              onClick={() => setReloadKey((key) => key + 1)}
              aria-label="Refresh overview"
              title="Refresh"
              className="hidden sm:inline-flex"
            >
              <RefreshCw className={cn(loading && 'animate-spin')} aria-hidden="true" />
            </Button>
            <Button asChild variant="outline" className="hidden sm:inline-flex">
              <Link to="/demo">Test form</Link>
            </Button>
            <Button asChild>
              <Link to="/brain?tab=documents&upload=1">
                <Upload aria-hidden="true" />
                <span className="hidden sm:inline">Upload document</span>
                <span className="sm:hidden">Upload</span>
              </Link>
            </Button>
          </>
        }
      />

      {error && !data && (
        <Card className="flex flex-col items-start justify-between gap-3 px-4 py-4 sm:flex-row sm:items-center">
          <p className="text-[13px] text-foreground">Couldn&apos;t load the overview. {error}</p>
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

      {loading && !data && (
        <div>
          <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-5">
            {Array.from({ length: 5 }).map((_, index) => (
              <Card key={index} className="p-4">
                <Skeleton className="h-3.5 w-24" />
                <Skeleton className="mt-4 h-7 w-14" />
              </Card>
            ))}
          </div>
          <div className="mt-4 grid gap-4 lg:grid-cols-[minmax(0,1.6fr)_minmax(0,1fr)]">
            <Card className="p-5">
              <Skeleton className="h-4 w-36" />
              <div className="mt-5 space-y-4">
                <Skeleton className="h-10 w-full" />
                <Skeleton className="h-10 w-full" />
                <Skeleton className="h-10 w-full" />
              </div>
            </Card>
            <Card className="p-5">
              <Skeleton className="h-4 w-28" />
              <div className="mt-5 space-y-4">
                <Skeleton className="h-10 w-full" />
                <Skeleton className="h-10 w-full" />
                <Skeleton className="h-10 w-full" />
              </div>
            </Card>
          </div>
        </div>
      )}

      {data && (
        <>
          <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-5">
            {stats.map((stat) => (
              <Card key={stat.label} className="p-4">
                <div className="flex items-center justify-between gap-2">
                  <span className="text-xs font-medium text-muted-foreground">{stat.label}</span>
                  <stat.icon className="size-4 text-muted-foreground/70" aria-hidden="true" />
                </div>
                <div className="mt-3 flex items-baseline gap-2">
                  <span className="text-2xl font-semibold tabular-nums tracking-[-0.03em] text-foreground">
                    {stat.value}
                  </span>
                  <span className="text-[11px] text-muted-foreground">{stat.note}</span>
                </div>
              </Card>
            ))}
          </div>

          <div className="mt-4 grid gap-4 lg:grid-cols-[minmax(0,1.6fr)_minmax(0,1fr)]">
            <Card className="overflow-hidden">
              <div className="flex items-center justify-between border-b border-border px-4 py-3 sm:px-5">
                <h2 className="text-[13px] font-semibold text-foreground">Recent documents</h2>
                <Link
                  to="/brain?tab=documents"
                  className="inline-flex items-center gap-1 text-xs text-muted-foreground transition-colors hover:text-foreground"
                >
                  View all
                  <ArrowRight className="size-3" aria-hidden="true" />
                </Link>
              </div>

              {data.recent_sources.length === 0 ? (
                <div className="flex flex-col items-center justify-center px-6 py-12 text-center">
                  <span className="flex size-9 items-center justify-center rounded-lg border border-border bg-background text-muted-foreground">
                    <Database className="size-4" aria-hidden="true" />
                  </span>
                  <p className="mt-3 text-[13px] font-medium text-foreground">
                    No documents yet
                  </p>
                  <p className="mt-1 max-w-xs text-xs leading-relaxed text-muted-foreground">
                    Upload a resume, payslip or notes. Auto Form reads them into your brain.
                  </p>
                  <Button asChild size="sm" className="mt-4">
                    <Link to="/brain?tab=documents&upload=1">
                      <Upload aria-hidden="true" />
                      Upload document
                    </Link>
                  </Button>
                </div>
              ) : (
                <div className="divide-y divide-border">
                  {data.recent_sources.map((source) => {
                    const meta = sourceKindMeta(source.kind);
                    return (
                      <Link
                        key={source.id}
                        to="/brain?tab=documents"
                        className="flex items-center gap-3 px-4 py-3 transition-colors hover:bg-foreground/[0.025] sm:px-5"
                      >
                        <span className="flex size-8 shrink-0 items-center justify-center rounded-lg border border-border bg-background text-muted-foreground">
                          <meta.icon className="size-4" aria-hidden="true" />
                        </span>
                        <div className="min-w-0 flex-1">
                          <p className="truncate text-[13px] font-medium text-foreground">
                            {source.name}
                          </p>
                          <p className="mt-0.5 truncate text-xs text-muted-foreground">
                            {meta.label} · {formatBytes(source.size_bytes)} ·{' '}
                            {relativeTime(source.created_at)}
                          </p>
                        </div>
                        <Badge variant="success">Ready</Badge>
                      </Link>
                    );
                  })}
                </div>
              )}
            </Card>

            <Card className="overflow-hidden">
              <div className="flex items-center justify-between border-b border-border px-4 py-3 sm:px-5">
                <h2 className="text-[13px] font-semibold text-foreground">Recent activity</h2>
                <Link
                  to="/activity"
                  className="inline-flex items-center gap-1 text-xs text-muted-foreground transition-colors hover:text-foreground"
                >
                  View all
                  <ArrowRight className="size-3" aria-hidden="true" />
                </Link>
              </div>

              {data.recent_activity.length === 0 ? (
                <p className="px-5 py-10 text-center text-xs text-muted-foreground">
                  Activity will appear here as you work.
                </p>
              ) : (
                <div className="divide-y divide-border">
                  {data.recent_activity.map((event) => {
                    const meta = activityMeta(event.event_type);
                    return (
                      <div key={event.id} className="flex items-start gap-3 px-4 py-3 sm:px-5">
                        <span
                          className={cn(
                            'flex size-7 shrink-0 items-center justify-center rounded-md',
                            activityToneClasses[meta.tone],
                          )}
                        >
                          <meta.icon className="size-3.5" aria-hidden="true" />
                        </span>
                        <div className="min-w-0 flex-1">
                          <div className="flex items-baseline justify-between gap-2">
                            <p className="truncate text-[13px] font-medium text-foreground">
                              {event.title}
                            </p>
                            <time
                              dateTime={event.created_at}
                              className="shrink-0 text-[11px] text-muted-foreground"
                            >
                              {relativeTime(event.created_at)}
                            </time>
                          </div>
                          <p className="mt-0.5 line-clamp-2 text-xs leading-relaxed text-muted-foreground">
                            {event.description}
                          </p>
                        </div>
                      </div>
                    );
                  })}
                </div>
              )}
            </Card>
          </div>
        </>
      )}
    </div>
  );
}
