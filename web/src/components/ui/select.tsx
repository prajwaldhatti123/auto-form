import { forwardRef, type ComponentProps } from 'react';

import { ChevronDown } from 'lucide-react';

import { cn } from '@/lib/utils';

const Select = forwardRef<HTMLSelectElement, ComponentProps<'select'>>(
  ({ className, children, ...props }, ref) => (
    <div className="relative">
      <select
        ref={ref}
        className={cn(
          'flex h-9 w-full appearance-none rounded-lg border border-input bg-background px-3 pr-8 text-base text-foreground sm:text-sm outline-none transition-[border-color,box-shadow] duration-150 hover:border-foreground/20 focus-visible:border-accent/60 focus-visible:ring-[3px] focus-visible:ring-ring/15 disabled:cursor-not-allowed disabled:opacity-50',
          className,
        )}
        {...props}
      >
        {children}
      </select>
      <ChevronDown
        aria-hidden="true"
        className="pointer-events-none absolute right-2.5 top-1/2 size-3.5 -translate-y-1/2 text-muted-foreground"
      />
    </div>
  ),
);

Select.displayName = 'Select';

export { Select };
