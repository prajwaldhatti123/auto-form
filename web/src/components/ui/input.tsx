import { forwardRef, type ComponentProps } from 'react';

import { cn } from '@/lib/utils';

const Input = forwardRef<HTMLInputElement, ComponentProps<'input'>>(
  ({ className, type, ...props }, ref) => (
    <input
      ref={ref}
      type={type}
      className={cn(
        'flex h-9 w-full rounded-lg border border-input bg-background px-3 text-base text-foreground sm:text-sm outline-none transition-[border-color,box-shadow] duration-150 placeholder:text-muted-foreground/60 hover:border-foreground/20 focus-visible:border-accent/60 focus-visible:ring-[3px] focus-visible:ring-ring/15 disabled:cursor-not-allowed disabled:opacity-50 aria-invalid:border-destructive/60 aria-invalid:focus-visible:ring-destructive/15',
        className,
      )}
      {...props}
    />
  ),
);

Input.displayName = 'Input';

export { Input };
