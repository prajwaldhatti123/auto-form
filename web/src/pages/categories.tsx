import { useEffect, useState } from 'react';

import { Braces, FolderKanban, Pencil, Plus, RefreshCw, Trash2 } from 'lucide-react';
import { Link, useNavigate } from 'react-router-dom';

import { CategoryDialog } from '@/components/category-dialog';
import { ConfirmDialog } from '@/components/confirm-dialog';
import { JsonDialog } from '@/components/json-dialog';
import { NewCategoryDialog } from '@/components/new-category-dialog';
import { PageHeader } from '@/components/page-header';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Card } from '@/components/ui/card';
import { Skeleton } from '@/components/ui/skeleton';
import { api, type CategorySummary } from '@/lib/api';
import { relativeTime } from '@/lib/format';
import { cn } from '@/lib/utils';

export function CategoriesPage() {
  const navigate = useNavigate();
  const [categories, setCategories] = useState<CategorySummary[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [actionError, setActionError] = useState<string | null>(null);
  const [reloadKey, setReloadKey] = useState(0);
  const [createOpen, setCreateOpen] = useState(false);
  const [jsonOpen, setJsonOpen] = useState(false);
  const [editingCategory, setEditingCategory] = useState<CategorySummary | null>(null);
  const [deleteTarget, setDeleteTarget] = useState<CategorySummary | null>(null);
  const [deleting, setDeleting] = useState(false);

  useEffect(() => {
    let ignore = false;
    setLoading(true);
    setError(null);

    api
      .categories()
      .then((response) => {
        if (!ignore) {
          setCategories(response.items);
        }
      })
      .catch((err: unknown) => {
        if (!ignore) {
          setError(err instanceof Error ? err.message : 'Could not load categories.');
        }
      })
      .finally(() => {
        if (!ignore) {
          setLoading(false);
        }
      });

    return () => {
      ignore = true;
    };
  }, [reloadKey]);

  function openCreateDialog() {
    setActionError(null);
    setCreateOpen(true);
  }

  function openEditDialog(category: CategorySummary) {
    setEditingCategory(category);
    setActionError(null);
  }

  function handleEdited() {
    setEditingCategory(null);
    setReloadKey((key) => key + 1);
  }

  async function handleDelete() {
    if (!deleteTarget) {
      return;
    }

    setDeleting(true);
    setActionError(null);

    try {
      await api.deleteCategory(deleteTarget.id);
      setDeleteTarget(null);
      setReloadKey((key) => key + 1);
    } catch (err) {
      setDeleteTarget(null);
      setActionError(err instanceof Error ? err.message : 'Could not delete the category.');
    } finally {
      setDeleting(false);
    }
  }

  return (
    <div>
      <PageHeader
        title="Categories"
        description="Group fields for a specific purpose like job applications, visa applications, or tax filing. Pick a category in the extension popup when filling a form."
        actions={
          <>
            <Button
              type="button"
              variant="outline"
              size="icon"
              onClick={() => setReloadKey((key) => key + 1)}
              aria-label="Refresh categories"
              title="Refresh"
              className="hidden sm:inline-flex"
            >
              <RefreshCw className={cn(loading && 'animate-spin')} aria-hidden="true" />
            </Button>
            <Button type="button" variant="outline" onClick={() => setJsonOpen(true)}>
              <Braces aria-hidden="true" />
              <span className="hidden sm:inline">Paste JSON</span>
              <span className="sm:hidden">JSON</span>
            </Button>
            <Button type="button" onClick={openCreateDialog}>
              <Plus aria-hidden="true" />
              <span className="hidden sm:inline">New category</span>
              <span className="sm:hidden">New</span>
            </Button>
          </>
        }
      />

      {actionError && (
        <div
          role="alert"
          className="mb-4 flex items-center justify-between gap-3 rounded-lg border border-destructive/25 bg-destructive/5 px-3 py-2.5 text-xs text-destructive"
        >
          <span>{actionError}</span>
          <Button type="button" size="sm" variant="outline" onClick={() => setActionError(null)}>
            Dismiss
          </Button>
        </div>
      )}

      {error && !loading && (
        <Card className="flex flex-col items-start justify-between gap-3 px-4 py-4 sm:flex-row sm:items-center">
          <p className="text-[13px] text-foreground">Couldn&apos;t load categories. {error}</p>
          <Button
            type="button"
            variant="outline"
            size="sm"
            onClick={() => setReloadKey((key) => key + 1)}
          >
            Retry
          </Button>
        </Card>
      )}

      {!error && loading && categories.length === 0 && (
        <div className="grid gap-3 sm:grid-cols-2">
          {Array.from({ length: 2 }).map((_, index) => (
            <Card key={index} className="p-4">
              <div className="flex items-start gap-3">
                <Skeleton className="size-9 shrink-0" />
                <div className="flex-1 space-y-2">
                  <Skeleton className="h-3.5 w-40" />
                  <Skeleton className="h-3 w-full" />
                  <Skeleton className="h-3 w-24" />
                </div>
              </div>
            </Card>
          ))}
        </div>
      )}

      {!error && !loading && categories.length === 0 && (
        <Card className="flex flex-col items-center justify-center px-6 py-14 text-center">
          <span className="flex size-10 items-center justify-center rounded-lg border border-border bg-background text-muted-foreground">
            <FolderKanban className="size-4" aria-hidden="true" />
          </span>
          <h2 className="mt-4 text-sm font-semibold text-foreground">No categories yet</h2>
          <p className="mt-1 max-w-sm text-[13px] leading-relaxed text-muted-foreground">
            Keep purpose-specific fields separate from your common profile. Start from a
            ready-made template for job roles, VC applications, tax filing and more.
          </p>
          <Button type="button" className="mt-5" onClick={openCreateDialog}>
            <Plus aria-hidden="true" />
            New category
          </Button>
        </Card>
      )}

      {categories.length > 0 && (
        <div className="grid gap-3 sm:grid-cols-2">
          {categories.map((category) => (
            <Card
              key={category.id}
              className="p-4 transition-colors duration-150 hover:border-foreground/15"
            >
              <div className="flex items-start justify-between gap-3">
                <Link
                  to={`/categories/${category.id}`}
                  className="flex min-w-0 flex-1 items-start gap-3 rounded-md outline-none focus-visible:ring-2 focus-visible:ring-ring/50"
                >
                  <span className="flex size-9 shrink-0 items-center justify-center rounded-lg border border-border bg-background text-muted-foreground">
                    <FolderKanban className="size-4" aria-hidden="true" />
                  </span>
                  <div className="min-w-0 flex-1">
                    <p className="truncate text-[13px] font-medium text-foreground">
                      {category.name}
                    </p>
                    <p className="mt-1 line-clamp-2 text-xs leading-relaxed text-muted-foreground">
                      {category.description || 'No description'}
                    </p>
                    <div className="mt-2.5 flex flex-wrap items-center gap-2 text-[11px] text-muted-foreground">
                      <Badge variant="outline">
                        {category.field_count} field{category.field_count === 1 ? '' : 's'}
                      </Badge>
                      <span>Updated {relativeTime(category.updated_at)}</span>
                    </div>
                  </div>
                </Link>

                <div className="flex shrink-0 items-center gap-0.5">
                  <Button
                    type="button"
                    variant="ghost"
                    size="icon-sm"
                    onClick={() => openEditDialog(category)}
                    aria-label={`Edit ${category.name}`}
                    title="Edit category"
                  >
                    <Pencil aria-hidden="true" />
                  </Button>
                  <Button
                    type="button"
                    variant="ghost"
                    size="icon-sm"
                    onClick={() => setDeleteTarget(category)}
                    aria-label={`Delete ${category.name}`}
                    title="Delete category"
                    className="hover:text-destructive"
                  >
                    <Trash2 aria-hidden="true" />
                  </Button>
                </div>
              </div>
            </Card>
          ))}
        </div>
      )}

      <NewCategoryDialog
        open={createOpen}
        onClose={() => setCreateOpen(false)}
        onCreated={(category) => navigate(`/categories/${category.id}`)}
      />

      <JsonDialog
        open={jsonOpen}
        title="New category from JSON"
        kind="category"
        load={api.exampleCategoryJson}
        submit={api.createCategoryFromJson}
        saveLabel="Create category"
        onClose={() => setJsonOpen(false)}
        onSaved={(result) => navigate(`/categories/${result.category_id}`)}
      />

      <CategoryDialog
        open={Boolean(editingCategory)}
        category={editingCategory}
        onClose={() => setEditingCategory(null)}
        onSaved={handleEdited}
      />

      <ConfirmDialog
        open={Boolean(deleteTarget)}
        onClose={() => {
          if (!deleting) {
            setDeleteTarget(null);
          }
        }}
        onConfirm={handleDelete}
        title="Delete category"
        description={
          deleteTarget
            ? `"${deleteTarget.name}" and its ${deleteTarget.field_count} field${deleteTarget.field_count === 1 ? '' : 's'} will be removed. Forms filled with this category will no longer have access to those fields. This cannot be undone.`
            : ''
        }
        busy={deleting}
      />
    </div>
  );
}
