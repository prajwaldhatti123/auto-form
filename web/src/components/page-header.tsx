import type { ReactNode } from 'react';

import { PageHeaderPortal } from '@/components/page-header-slot';

export function PageHeader({
  title,
  description,
  actions,
  filters,
}: {
  title: string;
  description?: string;
  actions?: ReactNode;
  filters?: ReactNode;
}) {
  return (
    <PageHeaderPortal>
      <div className="mx-auto flex w-full max-w-[1120px] flex-col gap-4 px-4 py-5 sm:px-6 lg:px-8">
        <div className="flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
          <div className="min-w-0">
            <h1 className="text-xl font-semibold tracking-[-0.02em] text-foreground sm:text-2xl">
              {title}
            </h1>
            {description && (
              <p className="mt-1 max-w-2xl text-[13px] leading-relaxed text-muted-foreground">
                {description}
              </p>
            )}
          </div>
          {actions && <div className="flex shrink-0 flex-wrap items-center gap-2">{actions}</div>}
        </div>
        {filters && (
          <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
            {filters}
          </div>
        )}
      </div>
    </PageHeaderPortal>
  );
}
