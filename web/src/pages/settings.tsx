import { useEffect, useState } from 'react';

import { CircleCheck, CircleOff, ExternalLink, ShieldAlert } from 'lucide-react';

import { LoadError } from '@/components/brain/shared';
import { PageHeader } from '@/components/page-header';
import { Card } from '@/components/ui/card';
import { Skeleton } from '@/components/ui/skeleton';
import { api, type AIStatus } from '@/lib/api';

const inr = new Intl.NumberFormat('en-IN', { style: 'currency', currency: 'INR', maximumFractionDigits: 2 });
const count = new Intl.NumberFormat('en-IN');

export function SettingsPage() {
  const [status, setStatus] = useState<AIStatus | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [reloadKey, setReloadKey] = useState(0);

  useEffect(() => {
    let ignore = false;
    setLoading(true);
    setError(null);
    api
      .aiStatus()
      .then((response) => {
        if (!ignore) {
          setStatus(response);
        }
      })
      .catch((err: unknown) => {
        if (!ignore) {
          setError(err instanceof Error ? err.message : 'Could not load AI settings.');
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

  const usage = status?.usageThisMonth;

  return (
    <div>
      <PageHeader title="Settings" description="How this Auto Form app uses AI." />

      {error && !loading && (
        <LoadError what="AI settings" error={error} onRetry={() => setReloadKey((key) => key + 1)} />
      )}

      {!error && (
        <Card className="overflow-hidden">
          <div className="border-b border-border px-4 py-4 sm:px-5">
            <h2 className="text-[13px] font-semibold text-foreground">AI form filling</h2>
            <p className="mt-1 text-xs leading-relaxed text-muted-foreground">
              Sarvam AI fills the fields plain matching cannot: converted salaries, dropdowns and written
              answers. One key serves everyone who uses this app.
            </p>
          </div>

          <dl className="divide-y divide-border">
            <div className="flex flex-col gap-1 px-4 py-3.5 sm:flex-row sm:items-center sm:justify-between sm:px-5">
              <dt className="text-xs text-muted-foreground">Status</dt>
              <dd className="text-[13px] text-foreground">
                {loading || !status ? (
                  <Skeleton className="h-4 w-40" />
                ) : status.keySet ? (
                  <span className="flex items-center gap-1.5 text-success">
                    <CircleCheck className="size-4" aria-hidden="true" />
                    Sarvam key is set
                  </span>
                ) : (
                  <span className="flex items-start gap-1.5">
                    <CircleOff className="mt-0.5 size-4 shrink-0 text-muted-foreground" aria-hidden="true" />
                    <span>
                      No key: AI filling is off. Set <code className="font-mono text-xs">SARVAM_API_KEY</code> on
                      the server and restart.
                    </span>
                  </span>
                )}
              </dd>
            </div>
            <div className="flex flex-col gap-1 px-4 py-3.5 sm:flex-row sm:items-center sm:justify-between sm:px-5">
              <dt className="text-xs text-muted-foreground">Model</dt>
              <dd className="font-mono text-xs text-foreground">
                {loading || !status ? <Skeleton className="h-4 w-24" /> : status.model}
              </dd>
            </div>
            <div className="flex flex-col gap-1 px-4 py-3.5 sm:flex-row sm:items-center sm:justify-between sm:px-5">
              <dt className="text-xs text-muted-foreground">This month</dt>
              <dd className="text-[13px] text-foreground">
                {loading || !usage ? (
                  <Skeleton className="h-4 w-48" />
                ) : (
                  <>
                    {count.format(usage.requests)} request{usage.requests === 1 ? '' : 's'} · about{' '}
                    {inr.format(usage.estimatedInr)}
                    <span className="block text-xs text-muted-foreground sm:text-right">
                      {count.format(usage.promptTokens)} tokens in, {count.format(usage.completionTokens)} out
                    </span>
                  </>
                )}
              </dd>
            </div>
          </dl>

          <div className="flex gap-2.5 border-t border-border bg-warning/5 px-4 py-3.5 text-xs leading-relaxed text-foreground sm:px-5">
            <ShieldAlert className="mt-0.5 size-4 shrink-0 text-warning" aria-hidden="true" />
            <div>
              <p>
                By default Sarvam may use what is sent to it to train its models, and keeps it for 30 days.
                Whoever owns the key should turn off training in the Sarvam dashboard.
              </p>
              <a
                href="https://dashboard.sarvam.ai"
                target="_blank"
                rel="noreferrer"
                className="mt-1.5 inline-flex items-center gap-1 rounded-sm font-medium text-accent underline-offset-4 outline-none hover:underline focus-visible:ring-2 focus-visible:ring-ring/50"
              >
                Open the Sarvam dashboard
                <ExternalLink className="size-3" aria-hidden="true" />
                <span className="sr-only">(opens in a new tab)</span>
              </a>
              <p className="mt-1.5 text-muted-foreground">
                Values that look like IDs (PAN, Aadhaar, passport, bank account, card numbers, date of birth),
                and any fact you mark sensitive, are kept on this machine when filling forms and are masked in
                text documents before they are read. Scans and photos are the exception: the image itself is sent
                to Sarvam to be read, so don&apos;t upload scans of ID cards.
              </p>
            </div>
          </div>
        </Card>
      )}
    </div>
  );
}
