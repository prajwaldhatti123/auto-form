import { useEffect, useState } from 'react';

import { ArrowLeft, Braces, FileText, FolderKanban, Pencil, Plus, Trash2 } from 'lucide-react';
import { Link, useNavigate, useParams } from 'react-router-dom';

import { CategoryDialog } from '@/components/category-dialog';
import { CategoryFieldDialog } from '@/components/category-field-dialog';
import { ConfirmDialog } from '@/components/confirm-dialog';
import { JsonDialog } from '@/components/json-dialog';
import { PageHeader } from '@/components/page-header';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Card } from '@/components/ui/card';
import { Skeleton } from '@/components/ui/skeleton';
import {
  ApiError,
  api,
  type CategoryDetail,
  type CategoryField,
} from '@/lib/api';
import { relativeTime } from '@/lib/format';
import { FIELD_TYPE_LABELS } from '@/lib/profile';

export function CategoryDetailPage() {
  const { categoryId = '' } = useParams();
  const navigate = useNavigate();
  const [category, setCategory] = useState<CategoryDetail | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [notFound, setNotFound] = useState(false);
  const [reloadKey, setReloadKey] = useState(0);
  const [jsonOpen, setJsonOpen] = useState(false);
  const [categoryDialogOpen, setCategoryDialogOpen] = useState(false);
  const [fieldDialogOpen, setFieldDialogOpen] = useState(false);
  const [editingField, setEditingField] = useState<CategoryField | null>(null);
  const [deleteField, setDeleteField] = useState<CategoryField | null>(null);
  const [deletingField, setDeletingField] = useState(false);
  const [deleteCategoryOpen, setDeleteCategoryOpen] = useState(false);
  const [deletingCategory, setDeletingCategory] = useState(false);
  const [actionError, setActionError] = useState<string | null>(null);

  useEffect(() => {
    if (!categoryId) {
      return;
    }

    let ignore = false;
    setLoading(true);
    setError(null);
    setNotFound(false);

    api
      .category(categoryId)
      .then((response) => {
        if (!ignore) {
          setCategory(response);
        }
      })
      .catch((err: unknown) => {
        if (!ignore) {
          setCategory(null);
          if (err instanceof ApiError && err.status === 404) {
            setNotFound(true);
          } else {
            setError(err instanceof Error ? err.message : 'Could not load this category.');
          }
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
  }, [categoryId, reloadKey]);

  function openCreateField() {
    setEditingField(null);
    setActionError(null);
    setFieldDialogOpen(true);
  }

  function openEditField(field: CategoryField) {
    setEditingField(field);
    setActionError(null);
    setFieldDialogOpen(true);
  }

  function handleFieldSaved(response: CategoryDetail) {
    setCategory(response);
    setFieldDialogOpen(false);
    setEditingField(null);
  }

  function handleCategorySaved(updated: CategoryDetail) {
    setCategory(updated);
    setCategoryDialogOpen(false);
  }

  async function handleDeleteField() {
    if (!deleteField) {
      return;
    }

    setDeletingField(true);
    setActionError(null);

    try {
      const response = await api.deleteCategoryField(categoryId, deleteField.key);
      setCategory(response);
      setDeleteField(null);
    } catch (err) {
      setActionError(err instanceof Error ? err.message : 'Could not delete the field.');
      setDeleteField(null);
    } finally {
      setDeletingField(false);
    }
  }

  async function handleDeleteCategory() {
    setDeletingCategory(true);
    setActionError(null);

    try {
      await api.deleteCategory(categoryId);
      setDeleteCategoryOpen(false);
      navigate('/categories');
    } catch (err) {
      setActionError(err instanceof Error ? err.message : 'Could not delete the category.');
      setDeleteCategoryOpen(false);
    } finally {
      setDeletingCategory(false);
    }
  }

  return (
    <div>
      <Link
        to="/categories"
        className="inline-flex items-center gap-1.5 rounded-lg text-[13px] text-muted-foreground outline-none transition-colors hover:text-foreground focus-visible:ring-2 focus-visible:ring-ring/50"
      >
        <ArrowLeft className="size-4" aria-hidden="true" />
        All categories
      </Link>

      {loading && !category && (
        <Card className="mt-5 space-y-4 p-5">
          <Skeleton className="h-6 w-48" />
          <Skeleton className="h-3.5 w-72 max-w-full" />
          <Skeleton className="mt-4 h-10 w-full" />
          <Skeleton className="h-10 w-full" />
        </Card>
      )}

      {!loading && notFound && (
        <Card className="mt-5 flex flex-col items-start justify-between gap-3 px-4 py-4 sm:flex-row sm:items-center">
          <p className="text-[13px] text-foreground">This category no longer exists.</p>
          <Button asChild variant="outline" size="sm">
            <Link to="/categories">Back to categories</Link>
          </Button>
        </Card>
      )}

      {!loading && error && (
        <Card className="mt-5 flex flex-col items-start justify-between gap-3 px-4 py-4 sm:flex-row sm:items-center">
          <p className="text-[13px] text-foreground">Couldn&apos;t load this category. {error}</p>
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

      {category && (
        <>
          <div className="mt-5">
            <PageHeader
              title={category.name}
              description={
                category.description ||
                'Fields specific to this category. They match before common profile fields when this category is selected.'
              }
              actions={
                <>
                  <Button
                    type="button"
                    variant="outline"
                    size="sm"
                    onClick={() => setJsonOpen(true)}
                    aria-label="Edit as JSON"
                  >
                    <Braces aria-hidden="true" />
                    <span className="hidden sm:inline">Edit as JSON</span>
                  </Button>
                  <Button
                    type="button"
                    variant="outline"
                    size="sm"
                    onClick={() => setCategoryDialogOpen(true)}
                    aria-label="Edit category"
                  >
                    <Pencil aria-hidden="true" />
                    <span className="hidden sm:inline">Edit category</span>
                  </Button>
                  <Button
                    type="button"
                    variant="ghost"
                    size="sm"
                    onClick={() => setDeleteCategoryOpen(true)}
                    aria-label="Delete"
                    className="text-muted-foreground hover:text-destructive"
                  >
                    <Trash2 aria-hidden="true" />
                    <span className="hidden sm:inline">Delete</span>
                  </Button>
                  <Button type="button" onClick={openCreateField}>
                    <Plus aria-hidden="true" />
                    Add field
                  </Button>
                </>
              }
            />
          </div>

          {actionError && (
            <div
              role="alert"
              className="mb-4 flex items-center justify-between gap-3 rounded-lg border border-destructive/25 bg-destructive/5 px-3 py-2.5 text-xs text-destructive"
            >
              <span>{actionError}</span>
              <Button
                type="button"
                size="sm"
                variant="outline"
                onClick={() => setActionError(null)}
              >
                Dismiss
              </Button>
            </div>
          )}

          <div className="mb-3 flex flex-wrap items-center gap-2 text-xs text-muted-foreground">
            <Badge variant="outline">
              {category.field_count} field{category.field_count === 1 ? '' : 's'}
            </Badge>
            <span>Updated {relativeTime(category.updated_at)}</span>
          </div>

          <Card className="overflow-hidden">
            {category.fields.length === 0 ? (
              <div className="flex flex-col items-center justify-center px-6 py-12 text-center">
                <span className="flex size-10 items-center justify-center rounded-lg border border-border bg-background text-muted-foreground">
                  <FolderKanban className="size-4" aria-hidden="true" />
                </span>
                <h2 className="mt-4 text-sm font-semibold text-foreground">
                  No fields in this category yet
                </h2>
                <p className="mt-1 max-w-sm text-[13px] leading-relaxed text-muted-foreground">
                  Add labels, values, and types for this purpose. You can optionally link each field
                  to an uploaded document.
                </p>
                <Button type="button" className="mt-5" onClick={openCreateField}>
                  <Plus aria-hidden="true" />
                  Add first field
                </Button>
              </div>
            ) : (
              <div className="divide-y divide-border">
                {category.fields.map((field) => (
                  <div key={field.key} className="px-4 py-3.5 sm:px-5">
                    <div className="flex items-start justify-between gap-3">
                      <div className="min-w-0">
                        <div className="flex flex-wrap items-center gap-1.5">
                          <p className="text-[13px] font-medium text-foreground">{field.label}</p>
                          <Badge variant="outline">{FIELD_TYPE_LABELS[field.type]}</Badge>
                          {field.source_id && field.source_name && (
                            <Link
                              to={`/brain?tab=documents&source=${encodeURIComponent(field.source_id)}`}
                              title={`Linked document: ${field.source_name}`}
                              className="inline-flex max-w-full items-center gap-1 rounded-md border border-border bg-background px-1.5 py-0.5 text-[11px] leading-4 text-muted-foreground transition-colors hover:text-foreground"
                            >
                              <FileText className="size-3 shrink-0" aria-hidden="true" />
                              <span className="max-w-[180px] truncate">{field.source_name}</span>
                            </Link>
                          )}
                        </div>
                        <p className="mt-1.5 line-clamp-3 whitespace-pre-wrap break-words text-sm leading-relaxed text-foreground/90">
                          {field.value.trim() ? (
                            field.value
                          ) : (
                            <span className="text-muted-foreground">No value</span>
                          )}
                        </p>
                      </div>

                      <div className="flex shrink-0 items-center gap-0.5">
                        <Button
                          type="button"
                          variant="ghost"
                          size="icon-sm"
                          onClick={() => openEditField(field)}
                          aria-label={`Edit ${field.label}`}
                          title="Edit field"
                        >
                          <Pencil aria-hidden="true" />
                        </Button>
                        <Button
                          type="button"
                          variant="ghost"
                          size="icon-sm"
                          onClick={() => setDeleteField(field)}
                          aria-label={`Delete ${field.label}`}
                          title="Delete field"
                          className="hover:text-destructive"
                        >
                          <Trash2 aria-hidden="true" />
                        </Button>
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </Card>

          <p className="mt-4 text-xs leading-relaxed text-muted-foreground">
            Pick this category in the extension popup before filling a form. Category fields match
            before common profile fields.
          </p>

          <CategoryDialog
            open={categoryDialogOpen}
            category={category}
            onClose={() => setCategoryDialogOpen(false)}
            onSaved={handleCategorySaved}
          />

          <JsonDialog
            open={jsonOpen}
            title={`Edit "${category.name}" as JSON`}
            kind="category"
            load={() => api.categoryJson(categoryId)}
            submit={(text, dryRun) => api.saveCategoryJson(categoryId, text, dryRun)}
            onClose={() => setJsonOpen(false)}
            onSaved={() => {
              setJsonOpen(false);
              setReloadKey((key) => key + 1);
            }}
          />

          <CategoryFieldDialog
            open={fieldDialogOpen}
            mode={editingField ? 'edit' : 'create'}
            categoryId={categoryId}
            categoryName={category.name}
            field={editingField}
            onClose={() => {
              setFieldDialogOpen(false);
              setEditingField(null);
            }}
            onSaved={handleFieldSaved}
          />

          <ConfirmDialog
            open={Boolean(deleteField)}
            onClose={() => {
              if (!deletingField) {
                setDeleteField(null);
              }
            }}
            onConfirm={handleDeleteField}
            title="Delete category field"
            description={
              deleteField
                ? `"${deleteField.label}" will be removed from "${category.name}". This cannot be undone.`
                : ''
            }
            busy={deletingField}
          />

          <ConfirmDialog
            open={deleteCategoryOpen}
            onClose={() => {
              if (!deletingCategory) {
                setDeleteCategoryOpen(false);
              }
            }}
            onConfirm={handleDeleteCategory}
            title="Delete category"
            description={`"${category.name}" and its ${category.field_count} field${category.field_count === 1 ? '' : 's'} will be removed. Forms filled with this category will no longer have access to those fields. This cannot be undone.`}
            busy={deletingCategory}
          />
        </>
      )}
    </div>
  );
}
