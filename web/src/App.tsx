import { useEffect } from 'react';

import { Route, Routes, useLocation } from 'react-router-dom';

import { LogoMark } from '@/components/logo';
import { AppShell } from '@/components/app-shell';
import { useSession } from '@/lib/session';
import { ActivityPage } from '@/pages/activity';
import { CategoriesPage } from '@/pages/categories';
import { CategoryDetailPage } from '@/pages/category-detail';
import { ChooseWorkspacePage } from '@/pages/choose-workspace';
import { DataSourcesPage } from '@/pages/data-sources';
import { DemoPage } from '@/pages/demo';
import { LoginPage } from '@/pages/login';
import { NotFoundPage } from '@/pages/not-found';
import { OverviewPage } from '@/pages/overview';
import { ProfilePage } from '@/pages/profile';
import { WorkspacePage } from '@/pages/workspace';

function ScrollToTop() {
  const { pathname } = useLocation();

  useEffect(() => {
    window.scrollTo(0, 0);
  }, [pathname]);

  return null;
}

export default function App() {
  const { account, workspace, loading } = useSession();

  if (loading) {
    return (
      <div className="flex h-screen items-center justify-center bg-background" aria-busy="true">
        <LogoMark className="size-8 animate-pulse" />
      </div>
    );
  }
  if (!account) {
    return <LoginPage />;
  }
  if (!workspace) {
    return <ChooseWorkspacePage />;
  }

  return (
    <>
      <ScrollToTop />
      <Routes key={workspace.id}>
        <Route element={<AppShell />}>
          <Route index element={<OverviewPage />} />
          <Route path="data-sources" element={<DataSourcesPage />} />
          <Route path="categories" element={<CategoriesPage />} />
          <Route path="categories/:categoryId" element={<CategoryDetailPage />} />
          <Route path="profile" element={<ProfilePage />} />
          <Route path="activity" element={<ActivityPage />} />
          <Route path="workspace" element={<WorkspacePage />} />
          <Route path="demo" element={<DemoPage />} />
          <Route path="*" element={<NotFoundPage />} />
        </Route>
      </Routes>
    </>
  );
}
