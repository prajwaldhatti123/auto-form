import { useEffect, useMemo, useState, type FormEvent } from 'react';

import { ArrowLeft, LoaderCircle, Plus, Search } from 'lucide-react';

import { FormError } from '@/components/form-error';
import { Modal } from '@/components/modal';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Skeleton } from '@/components/ui/skeleton';
import { Textarea } from '@/components/ui/textarea';
import { api, type CategoryDetail, type CategoryTemplate } from '@/lib/api';

type NewCategoryDialogProps = {
  open: boolean;
  onClose: () => void;
  onCreated: (category: CategoryDetail) => void;
};

/** Two steps: pick a template (or blank), then name the category. */
export function NewCategoryDialog({ open, onClose, onCreated }: NewCategoryDialogProps) {
  const [templates, setTemplates] = useState<CategoryTemplate[] | null>(null);
  const [query, setQuery] = useState('');
  const [picked, setPicked] = useState<CategoryTemplate | 'blank' | null>(null);
  const [name, setName] = useState('');
  const [description, setDescription] = useState('');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!open) {
      return;
    }
    let ignore = false;
    setQuery('');
    setPicked(null);
    setBusy(false);
    setError(null);
    api
      .categoryTemplates()
      .then((response) => {
        if (!ignore) {
          setTemplates(response.items);
        }
      })
      .catch((err: unknown) => {
        if (!ignore) {
          setTemplates([]);
          setError(err instanceof Error ? err.message : 'Could not load templates.');
        }
      });
    return () => {
      ignore = true;
    };
  }, [open]);

  const groups = useMemo(() => {
    const words = query.toLowerCase().split(/\s+/).filter(Boolean);
    const result = new Map<string, CategoryTemplate[]>();
    for (const template of templates ?? []) {
      const text = `${template.name} ${template.group} ${template.description}`.toLowerCase();
      if (words.every((word) => text.includes(word))) {
        result.set(template.group, [...(result.get(template.group) ?? []), template]);
      }
    }
    return [...result.entries()];
  }, [templates, query]);

  function pick(choice: CategoryTemplate | 'blank') {
    setPicked(choice);
    setName(choice === 'blank' ? '' : choice.name);
    setDescription(choice === 'blank' ? '' : choice.description);
    setError(null);
  }

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!picked || !name.trim() || busy) {
      return;
    }
    setBusy(true);
    setError(null);
    try {
      onCreated(
        await api.createCategory({
          name: name.trim(),
          description,
          ...(picked === 'blank' ? {} : { template_id: picked.id }),
        }),
      );
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not create the category.');
      setBusy(false);
    }
  }

  const template = picked === 'blank' ? null : picked;

  return (
    <Modal
      open={open}
      onClose={onClose}
      title="New category"
      description={
        picked
          ? 'You can rename it, and change its fields afterwards.'
          : 'Start from a template and fill in your answers, or start blank.'
      }
      disableClose={busy}
      className={picked ? 'max-w-md' : 'max-w-2xl'}
      footer={
        picked ? (
          <>
            <Button
              type="button"
              variant="ghost"
              onClick={() => {
                setPicked(null);
                setError(null);
              }}
              disabled={busy}
              className="mr-auto"
            >
              <ArrowLeft aria-hidden="true" />
              Templates
            </Button>
            <Button type="submit" form="new-category-form" disabled={!name.trim() || busy}>
              {busy ? (
                <LoaderCircle className="animate-spin" aria-hidden="true" />
              ) : (
                <Plus aria-hidden="true" />
              )}
              Create category
            </Button>
          </>
        ) : (
          <Button type="button" variant="outline" onClick={() => pick('blank')}>
            <Plus aria-hidden="true" />
            Start blank
          </Button>
        )
      }
    >
      {picked ? (
        <form id="new-category-form" onSubmit={handleSubmit} className="space-y-4" noValidate>
          <div className="space-y-1.5">
            <Label htmlFor="new-category-name">Name</Label>
            <Input
              id="new-category-name"
              value={name}
              onChange={(event) => setName(event.target.value)}
              placeholder="What is it for?"
              maxLength={60}
              disabled={busy}
              autoFocus
            />
          </div>
          <div className="space-y-1.5">
            <Label htmlFor="new-category-description">Description (optional)</Label>
            <Textarea
              id="new-category-description"
              value={description}
              onChange={(event) => setDescription(event.target.value)}
              rows={2}
              maxLength={240}
              disabled={busy}
            />
          </div>
          {template && (
            <div>
              <p className="text-xs font-medium text-foreground">
                {template.fields.length} fields included
              </p>
              <div className="mt-2 flex flex-wrap gap-1.5">
                {template.fields.map((field) => (
                  <Badge key={field.label} variant="outline">
                    {field.label}
                  </Badge>
                ))}
              </div>
            </div>
          )}
          <FormError message={error} />
        </form>
      ) : (
        <div className="space-y-5">
          <div className="relative">
            <Search
              className="pointer-events-none absolute left-3 top-1/2 size-4 -translate-y-1/2 text-muted-foreground"
              aria-hidden="true"
            />
            <Input
              type="search"
              value={query}
              onChange={(event) => setQuery(event.target.value)}
              placeholder="Search templates"
              aria-label="Search templates"
              className="pl-9"
              autoFocus
            />
          </div>
          <FormError message={error} />
          {templates === null && <Skeleton className="h-64 w-full" />}
          {templates !== null && !error && groups.length === 0 && (
            <p className="py-8 text-center text-[13px] text-muted-foreground">
              No template matches &ldquo;{query}&rdquo;. Start blank instead.
            </p>
          )}
          {groups.map(([group, items]) => (
            <section key={group}>
              <h3 className="text-xs font-medium text-muted-foreground">{group}</h3>
              <div className="mt-2 grid gap-2 sm:grid-cols-2">
                {items.map((item) => (
                  <button
                    key={item.id}
                    type="button"
                    onClick={() => pick(item)}
                    className="rounded-lg border border-border bg-background px-3 py-2.5 text-left outline-none transition-colors hover:border-foreground/20 focus-visible:ring-2 focus-visible:ring-ring/50"
                  >
                    <span className="flex items-baseline justify-between gap-2">
                      <span className="text-[13px] font-medium text-foreground">{item.name}</span>
                      <span className="shrink-0 text-[11px] text-muted-foreground">
                        {item.fields.length} fields
                      </span>
                    </span>
                    <span className="mt-0.5 block text-xs leading-relaxed text-muted-foreground">
                      {item.description}
                    </span>
                  </button>
                ))}
              </div>
            </section>
          ))}
        </div>
      )}
    </Modal>
  );
}
