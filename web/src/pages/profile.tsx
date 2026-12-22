import { useEffect, useMemo, useState } from 'react';

import { ArrowRight, Braces, Check, FolderKanban, LoaderCircle, Save } from 'lucide-react';
import { Link } from 'react-router-dom';

import { JsonDialog } from '@/components/json-dialog';
import { PageHeader } from '@/components/page-header';
import { Button } from '@/components/ui/button';
import { Card } from '@/components/ui/card';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Skeleton } from '@/components/ui/skeleton';
import { Textarea } from '@/components/ui/textarea';
import { api, type ProfileField } from '@/lib/api';
import { htmlInputType } from '@/lib/profile';

function toValues(fields: ProfileField[]): Record<string, string> {
  return Object.fromEntries(fields.map((field) => [field.key, field.value]));
}

export function ProfilePage() {
  const [fields, setFields] = useState<ProfileField[]>([]);
  const [values, setValues] = useState<Record<string, string>>({});
  const [original, setOriginal] = useState<Record<string, string>>({});
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [reloadKey, setReloadKey] = useState(0);
  const [saving, setSaving] = useState(false);
  const [saveError, setSaveError] = useState<string | null>(null);
  const [saved, setSaved] = useState(false);
  const [jsonOpen, setJsonOpen] = useState(false);

  useEffect(() => {
    let ignore = false;
    setLoading(true);
    setError(null);
    setSaved(false);

    api
      .profile()
      .then((response) => {
        if (!ignore) {
          const next = toValues(response.fields);
          setFields(response.fields);
          setValues(next);
          setOriginal(next);
        }
      })
      .catch((err: unknown) => {
        if (!ignore) {
          setError(err instanceof Error ? err.message : 'Could not load your profile.');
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

  useEffect(() => {
    if (!saved) {
      return;
    }
    const timer = window.setTimeout(() => setSaved(false), 3000);
    return () => window.clearTimeout(timer);
  }, [saved]);

  const grouped = useMemo(() => {
    const categories = new Map<string, ProfileField[]>();
    for (const field of fields) {
      const list = categories.get(field.category) ?? [];
      list.push(field);
      categories.set(field.category, list);
    }
    return Array.from(categories.entries());
  }, [fields]);

  const dirty = fields.some((field) => (values[field.key] ?? '') !== (original[field.key] ?? ''));
  const filledCount = fields.filter((field) => (values[field.key] ?? '').trim() !== '').length;

  async function handleSave() {
    setSaving(true);
    setSaveError(null);
    setSaved(false);

    try {
      const response = await api.updateProfile(values);
      const next = toValues(response.fields);
      setFields(response.fields);
      setValues(next);
      setOriginal(next);
      setSaved(true);
    } catch (err) {
      setSaveError(err instanceof Error ? err.message : 'Could not save your profile.');
    } finally {
      setSaving(false);
    }
  }

  function handleDiscard() {
    setValues(original);
    setSaveError(null);
    setSaved(false);
  }

  return (
    <div>
      <PageHeader
        title="Profile"
        description="Common fields Auto Form uses for every form. Purpose-specific fields live in Categories."
        actions={
          <>
            {saved && !dirty && (
              <span className="hidden items-center gap-1.5 text-xs font-medium text-success sm:inline-flex">
                <Check className="size-3.5" aria-hidden="true" />
                Saved
              </span>
            )}
            {dirty && (
              <Button
                type="button"
                variant="ghost"
                onClick={handleDiscard}
                disabled={saving}
                className="hidden sm:inline-flex"
              >
                Discard
              </Button>
            )}
            <Button
              type="button"
              variant="outline"
              onClick={() => setJsonOpen(true)}
              disabled={dirty || saving || fields.length === 0}
              title={dirty ? 'Save or discard your changes first' : 'Edit all fields as JSON'}
            >
              <Braces aria-hidden="true" />
              <span className="hidden sm:inline">Edit as JSON</span>
              <span className="sm:hidden">JSON</span>
            </Button>
            <Button type="button" onClick={handleSave} disabled={!dirty || saving}>
              {saving ? (
                <LoaderCircle className="animate-spin" aria-hidden="true" />
              ) : (
                <Save aria-hidden="true" />
              )}
              Save changes
            </Button>
          </>
        }
      />

      {saveError && (
        <div
          role="alert"
          className="mb-4 max-w-3xl rounded-lg border border-destructive/25 bg-destructive/5 px-3 py-2.5 text-xs text-destructive"
        >
          {saveError}
        </div>
      )}

      {error && !loading && (
        <Card className="flex flex-col items-start justify-between gap-3 px-4 py-4 sm:flex-row sm:items-center">
          <p className="text-[13px] text-foreground">Couldn&apos;t load your profile. {error}</p>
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

      {loading && fields.length === 0 && (
        <Card className="max-w-3xl space-y-5 p-5">
          <Skeleton className="h-3.5 w-20" />
          <div className="grid gap-4 sm:grid-cols-2">
            {Array.from({ length: 4 }).map((_, index) => (
              <div key={index} className="space-y-2">
                <Skeleton className="h-3 w-24" />
                <Skeleton className="h-9 w-full" />
              </div>
            ))}
          </div>
          <Skeleton className="h-3.5 w-20" />
          <div className="grid gap-4 sm:grid-cols-2">
            {Array.from({ length: 2 }).map((_, index) => (
              <div key={index} className="space-y-2">
                <Skeleton className="h-3 w-24" />
                <Skeleton className="h-9 w-full" />
              </div>
            ))}
          </div>
        </Card>
      )}

      {fields.length > 0 && (
        <>
          <div className="mb-4 flex max-w-3xl flex-col gap-2 rounded-lg border border-border bg-card px-4 py-3 text-xs leading-relaxed text-muted-foreground sm:flex-row sm:items-center sm:justify-between">
            <span className="inline-flex items-start gap-2">
              <FolderKanban className="mt-0.5 size-3.5 shrink-0" aria-hidden="true" />
              <span>
                Profile fields are matched for every form. For job, visa, tax, or other
                purpose-specific fields, create categories.
              </span>
            </span>
            <Link
              to="/categories"
              className="inline-flex shrink-0 items-center gap-1 font-medium text-foreground hover:underline"
            >
              Manage categories
              <ArrowRight className="size-3" aria-hidden="true" />
            </Link>
          </div>

          <p className="mb-3 text-xs text-muted-foreground">
            <span className="font-medium text-foreground">{filledCount}</span> of {fields.length}{' '}
            fields completed
          </p>

          <Card className="max-w-3xl overflow-hidden">
            {grouped.map(([category, categoryFields]) => (
              <section
                key={category}
                className="border-b border-border px-4 py-5 last:border-b-0 sm:px-5"
              >
                <h2 className="text-[11px] font-medium uppercase tracking-[0.12em] text-muted-foreground">
                  {category}
                </h2>
                <div className="mt-4 grid gap-4 sm:grid-cols-2">
                  {categoryFields.map((field) => {
                    const wide = field.type === 'long_text' || field.key === 'address';
                    const value = values[field.key] ?? '';
                    const inputId = `profile-${field.key}`;

                    return (
                      <div key={field.key} className={wide ? 'sm:col-span-2' : undefined}>
                        <Label htmlFor={inputId}>{field.label}</Label>
                        {field.type === 'long_text' ? (
                          <Textarea
                            id={inputId}
                            value={value}
                            onChange={(event) => {
                              setValues((current) => ({
                                ...current,
                                [field.key]: event.target.value,
                              }));
                              setSaved(false);
                            }}
                            rows={4}
                            maxLength={5000}
                            placeholder={field.label}
                            className="mt-1.5"
                          />
                        ) : (
                          <Input
                            id={inputId}
                            type={htmlInputType(field.type)}
                            value={value}
                            onChange={(event) => {
                              setValues((current) => ({
                                ...current,
                                [field.key]: event.target.value,
                              }));
                              setSaved(false);
                            }}
                            maxLength={5000}
                            placeholder={field.label}
                            className="mt-1.5"
                          />
                        )}
                      </div>
                    );
                  })}
                </div>
              </section>
            ))}
          </Card>
        </>
      )}

      <JsonDialog
        open={jsonOpen}
        title="Edit profile as JSON"
        kind="profile"
        load={api.profileJson}
        submit={api.saveProfileJson}
        onClose={() => setJsonOpen(false)}
        onSaved={() => {
          setJsonOpen(false);
          setReloadKey((key) => key + 1);
        }}
      />
    </div>
  );
}
