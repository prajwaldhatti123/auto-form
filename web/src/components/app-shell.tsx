import { useEffect, useState } from 'react';

import {
  Activity,
  ArrowLeftRight,
  Brain,
  ChevronRight,
  ClipboardCheck,
  ExternalLink,
  FolderKanban,
  LayoutDashboard,
  LogOut,
  Menu,
  Settings,
  UserRound,
  Users,
  X,
  type LucideIcon,
} from 'lucide-react';
import { NavLink, Outlet, useLocation } from 'react-router-dom';

import { ApiStatus } from '@/components/api-status';
import { LogoMark } from '@/components/logo';
import { PageHeaderSlotProvider } from '@/components/page-header-slot';
import { ThemeToggle } from '@/components/theme-toggle';
import { Button } from '@/components/ui/button';
import { useSession } from '@/lib/session';
import { cn } from '@/lib/utils';

type NavItem = {
  to: string;
  label: string;
  icon: LucideIcon;
  end?: boolean;
};

const navSections: { label: string; items: NavItem[] }[] = [
  {
    label: 'Workspace',
    items: [
      { to: '/', label: 'Overview', icon: LayoutDashboard, end: true },
      { to: '/brain', label: 'Brain', icon: Brain },
      { to: '/activity', label: 'Activity', icon: Activity },
      { to: '/workspace', label: 'Members', icon: Users },
      { to: '/settings', label: 'Settings', icon: Settings },
    ],
  },
  {
    label: 'Form filling',
    items: [
      { to: '/profile', label: 'Profile', icon: UserRound },
      { to: '/categories', label: 'Categories', icon: FolderKanban },
      { to: '/demo', label: 'Test form', icon: ClipboardCheck },
    ],
  },
];

const pageLabels: Record<string, string> = {
  '/': 'Overview',
  '/brain': 'Brain',
  '/settings': 'Settings',
  '/profile': 'Profile',
  '/categories': 'Categories',
  '/activity': 'Activity',
  '/demo': 'Test form',
  '/workspace': 'Members',
};

export function AppShell() {
  const location = useLocation();
  const { account, workspace, leaveWorkspace, logout } = useSession();
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [pageHeaderSlot, setPageHeaderSlot] = useState<HTMLDivElement | null>(null);

  useEffect(() => {
    setSidebarOpen(false);
  }, [location.pathname]);

  const currentLabel =
    pageLabels[location.pathname] ??
    (location.pathname.startsWith('/categories/') ? 'Categories' : 'Not found');

  return (
    <PageHeaderSlotProvider slot={pageHeaderSlot}>
      <div className="h-screen overflow-hidden bg-background">
      {sidebarOpen && (
        <div
          aria-hidden="true"
          className="fixed inset-0 z-40 bg-black/60 lg:hidden"
          onClick={() => setSidebarOpen(false)}
        />
      )}

      <aside
        className={cn(
          'fixed inset-y-0 left-0 z-50 flex w-60 flex-col border-r border-border bg-sidebar transition-transform duration-200 lg:translate-x-0',
          sidebarOpen ? 'translate-x-0' : '-translate-x-full',
        )}
        aria-label="Sidebar"
      >
        <div className="flex h-14 shrink-0 items-center justify-between gap-2 border-b border-border px-4">
          <NavLink to="/" className="flex min-w-0 items-center gap-2.5" aria-label="Auto Form home">
            <LogoMark className="size-7 shrink-0" />
            <div className="min-w-0">
              <p className="truncate text-[13px] font-semibold leading-tight tracking-[-0.01em] text-foreground">
                Auto Form
              </p>
              <p className="truncate text-[11px] leading-tight text-muted-foreground">
                {workspace?.name}
              </p>
            </div>
          </NavLink>
          <Button
            type="button"
            variant="ghost"
            size="icon-sm"
            onClick={() => setSidebarOpen(false)}
            aria-label="Close navigation"
            className="lg:hidden"
          >
            <X aria-hidden="true" />
          </Button>
        </div>

        <nav className="flex-1 overflow-y-auto px-2.5 py-4">
          {navSections.map((section) => (
            <div key={section.label} className="mb-6 last:mb-0">
              <p className="px-2.5 pb-1.5 text-[10px] font-medium uppercase tracking-[0.12em] text-muted-foreground/70">
                {section.label}
              </p>
              <div className="space-y-0.5">
                {section.items.map((item) => (
                  <NavLink
                    key={item.to}
                    to={item.to}
                    end={item.end}
                    className={({ isActive }) =>
                      cn(
                        'flex h-8 items-center gap-2.5 rounded-md px-2.5 text-[13px] transition-colors',
                        isActive
                          ? 'bg-foreground/[0.07] font-medium text-foreground'
                          : 'text-muted-foreground hover:bg-foreground/[0.04] hover:text-foreground',
                      )
                    }
                  >
                    <item.icon className="size-4 shrink-0 opacity-80" aria-hidden="true" />
                    <span className="truncate">{item.label}</span>
                  </NavLink>
                ))}
              </div>
            </div>
          ))}
        </nav>

        <div className="shrink-0 border-t border-border p-2.5">
          <div className="px-2.5 pb-2">
            <ApiStatus />
          </div>
          <a
            href="/docs"
            target="_blank"
            rel="noreferrer"
            className="flex h-8 items-center justify-between rounded-md px-2.5 text-xs text-muted-foreground transition-colors hover:bg-foreground/[0.04] hover:text-foreground"
          >
            <span>API docs</span>
            <ExternalLink className="size-3.5" aria-hidden="true" />
          </a>
          {account && account.workspaces.length > 1 && (
            <button
              type="button"
              onClick={leaveWorkspace}
              className="flex h-8 w-full items-center justify-between rounded-md px-2.5 text-xs text-muted-foreground transition-colors hover:bg-foreground/[0.04] hover:text-foreground"
            >
              <span>Switch workspace</span>
              <ArrowLeftRight className="size-3.5" aria-hidden="true" />
            </button>
          )}
          <div className="mt-1 flex items-center gap-2.5 rounded-md py-1 pl-2.5">
            <span className="flex size-7 shrink-0 items-center justify-center rounded-md border border-border bg-background text-[10px] font-semibold uppercase text-foreground">
              {account?.username.slice(0, 2)}
            </span>
            <p className="min-w-0 flex-1 truncate text-xs font-medium text-foreground">
              {account?.username}
            </p>
            <Button
              type="button"
              variant="ghost"
              size="icon-sm"
              onClick={() => void logout()}
              aria-label="Log out"
              title="Log out"
            >
              <LogOut aria-hidden="true" />
            </Button>
          </div>
        </div>
      </aside>

      <div className="flex h-screen flex-col lg:pl-60">
        <header className="z-30 flex h-14 shrink-0 items-center justify-between gap-3 border-b border-border bg-background px-4 sm:px-6 lg:px-8">
          <div className="flex min-w-0 items-center gap-2.5">
            <Button
              type="button"
              variant="ghost"
              size="icon-sm"
              onClick={() => setSidebarOpen(true)}
              aria-label="Open navigation"
              className="lg:hidden"
            >
              <Menu aria-hidden="true" />
            </Button>
            <div className="hidden min-w-0 items-center gap-1.5 text-[13px] sm:flex">
              <span className="max-w-[200px] truncate text-muted-foreground">{workspace?.name}</span>
              <ChevronRight className="size-3.5 text-muted-foreground/60" aria-hidden="true" />
              <span className="truncate font-medium text-foreground">{currentLabel}</span>
            </div>
          </div>

          <div className="flex shrink-0 items-center gap-2">
            <ThemeToggle />
          </div>
        </header>

        <div ref={setPageHeaderSlot} className="shrink-0 bg-background" />

        <main className="min-h-0 flex-1 overflow-y-auto">
          <div className="mx-auto w-full max-w-[1120px] px-4 py-6 sm:px-6 sm:py-8 lg:px-8">
            <Outlet />
          </div>
        </main>
      </div>
      </div>
    </PageHeaderSlotProvider>
  );
}
