import { useHealth } from '@/hooks/use-health';
import { cn } from '@/lib/utils';

export function ApiStatus({ className }: { className?: string }) {
  const health = useHealth();

  const label =
    health.state === 'online'
      ? `API online${health.version ? ` · v${health.version}` : ''}`
      : health.state === 'checking'
        ? 'Checking API…'
        : 'API offline';

  return (
    <span className={cn('inline-flex items-center gap-2 text-xs text-muted-foreground', className)}>
      <span className="relative flex size-2" aria-hidden="true">
        {health.state === 'online' && (
          <span className="absolute inline-flex size-full animate-ping rounded-full bg-success opacity-50" />
        )}
        <span
          className={cn(
            'relative inline-flex size-2 rounded-full',
            health.state === 'online'
              ? 'bg-success'
              : health.state === 'offline'
                ? 'bg-destructive'
                : 'bg-muted-foreground/50',
          )}
        />
      </span>
      <span>{label}</span>
    </span>
  );
}
