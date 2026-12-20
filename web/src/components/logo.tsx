import { cn } from '@/lib/utils';

export function LogoMark({ className }: { className?: string }) {
  return (
    <svg viewBox="0 0 32 32" className={cn('size-8', className)} aria-hidden="true">
      <rect x="1" y="1" width="30" height="30" rx="9" style={{ fill: 'var(--foreground)' }} />
      <path
        d="M9.5 16.6l4.2 4.2 8.8-9.6"
        fill="none"
        strokeWidth="2.8"
        strokeLinecap="round"
        strokeLinejoin="round"
        style={{ stroke: 'var(--background)' }}
      />
      <circle cx="24" cy="8.5" r="2.5" style={{ fill: 'var(--accent)' }} />
    </svg>
  );
}

export function Logo({ className }: { className?: string }) {
  return (
    <span className={cn('inline-flex items-center gap-2.5', className)}>
      <LogoMark className="size-7" />
      <span className="text-[15px] font-semibold tracking-[-0.02em] text-foreground">
        Auto Form
      </span>
    </span>
  );
}
