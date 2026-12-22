import { ChevronRight } from 'lucide-react';

import { LogoMark } from '@/components/logo';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { useSession } from '@/lib/session';

export function ChooseWorkspacePage() {
  const { account, enterWorkspace, logout } = useSession();

  return (
    <main className="flex min-h-screen items-center justify-center bg-background px-4 py-10">
      <div className="w-full max-w-md">
        <LogoMark className="size-8" />
        <h1 className="mt-5 text-base font-semibold text-foreground">Choose a workspace</h1>
        <p className="mt-1 text-[13px] leading-relaxed text-muted-foreground">
          Each workspace has its own profile, categories and files.
        </p>
        <ul className="mt-5 space-y-2">
          {account?.workspaces.map((workspace) => (
            <li key={workspace.id}>
              <button
                type="button"
                onClick={() => enterWorkspace(workspace.id)}
                className="flex w-full items-center gap-3 rounded-xl border border-border bg-card px-4 py-3 text-left outline-none transition-colors hover:border-foreground/20 focus-visible:ring-2 focus-visible:ring-ring/50"
              >
                <span className="min-w-0 flex-1">
                  <span className="block truncate text-[13px] font-medium text-foreground">
                    {workspace.name}
                  </span>
                  <span className="mt-0.5 block text-xs text-muted-foreground">
                    {workspace.member_count} member{workspace.member_count === 1 ? '' : 's'}
                  </span>
                </span>
                <Badge variant="outline">{workspace.role === 'owner' ? 'Yours' : 'Member'}</Badge>
                <ChevronRight className="size-4 text-muted-foreground" aria-hidden="true" />
              </button>
            </li>
          ))}
        </ul>
        <div className="mt-5 flex items-center justify-between text-xs text-muted-foreground">
          <span>Logged in as {account?.username}</span>
          <Button type="button" variant="ghost" size="sm" onClick={() => void logout()}>
            Log out
          </Button>
        </div>
      </div>
    </main>
  );
}
