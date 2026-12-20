import { useEffect } from 'react';

import { Route, Routes, useLocation } from 'react-router-dom';

import { AppShell } from '@/components/app-shell';
import { ActivityPage } from '@/pages/activity';
import { CategoriesPage } from '@/pages/categories';
import { CategoryDetailPage } from '@/pages/category-detail';
import { DataSourcesPage } from '@/pages/data-sources';
import { DemoPage } from '@/pages/demo';
import { NotFoundPage } from '@/pages/not-found';
import { OverviewPage } from '@/pages/overview';
import { ProfilePage } from '@/pages/profile';

function ScrollToTop() {
  const { pathname } = useLocation();

  useEffect(() => {
    window.scrollTo(0, 0);
  }, [pathname]);

  return null;
}

export default function App() {
  return (
    <>
      <ScrollToTop />
      <Routes>
        <Route element={<AppShell />}>
          <Route index element={<OverviewPage />} />
          <Route path="data-sources" element={<DataSourcesPage />} />
          <Route path="categories" element={<CategoriesPage />} />
          <Route path="categories/:categoryId" element={<CategoryDetailPage />} />
          <Route path="profile" element={<ProfilePage />} />
          <Route path="activity" element={<ActivityPage />} />
          <Route path="demo" element={<DemoPage />} />
          <Route path="*" element={<NotFoundPage />} />
        </Route>
      </Routes>
    </>
  );
}
