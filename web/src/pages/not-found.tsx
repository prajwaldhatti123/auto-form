import { ArrowLeft } from 'lucide-react';
import { Link } from 'react-router-dom';

import { Button } from '@/components/ui/button';

export function NotFoundPage() {
  return (
    <div className="flex flex-col items-center justify-center py-24 text-center">
      <p className="font-mono text-xs text-muted-foreground">404</p>
      <h1 className="mt-2 text-xl font-semibold tracking-[-0.02em] text-foreground">
        Page not found
      </h1>
      <p className="mt-1 text-[13px] text-muted-foreground">
        The page you were looking for doesn&apos;t exist.
      </p>
      <Button asChild className="mt-5">
        <Link to="/">
          <ArrowLeft aria-hidden="true" />
          Back to overview
        </Link>
      </Button>
    </div>
  );
}
