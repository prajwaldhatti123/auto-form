import { useMemo, useState, type FormEvent } from 'react';

import { Braces, Check, Lightbulb, LoaderCircle, Lock, LockOpen, Pencil, Plus, Trash2, X } from 'lucide-react';

import { ErrorBanner, EmptyState, ListSkeleton, LoadError, useList } from '@/components/brain/shared';
import { ConfirmDialog } from '@/components/confirm-dialog';
import { FormError } from '@/components/form-error';
import { JsonDialog } from '@/components/json-dialog';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Card } from '@/components/ui/card';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Select } from '@/components/ui/select';
import { Textarea } from '@/components/ui/textarea';
import { api, type BrainFact, type FactInput } from '@/lib/api';
import { cn } from '@/lib/utils';

type Filter = 'all' | 'suggested' | 'confirmed';

const filters: { value: Filter; label: string }[] = [
  { value: 'all', label: 'All' },
  { value: 'suggested', label: 'To check' },
  { value: 'confirmed', label: 'Confirmed' },
];

const OWN = 'Added by you';

function groupName(fact: BrainFact): string {
  if (!fact.sourceId) {
    return OWN;
  }
  return fact.sourceDeleted || !fact.sourceName ? 'Deleted document' : fact.sourceName;
}

type Draft = { label: string; value: string; kind: 'fact' | 'story'; sensitive: boolean };

const emptyDraft: Draft = { label: '', value: '', kind: 'fact', sensitive: false };

function FactForm({
  initial,
  submitLabel,
  onSubmit,
  onCancel,
  idPrefix,
}: {
  initial: Draft;
  submitLabel: string;
  onSubmit: (draft: Draft) => Promise<void>;
  onCancel: () => void;
  idPrefix: string;
}) {
  const [draft, setDraft] = useState(initial);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!draft.label.trim() || !draft.value.trim()) {
      setError('Give the fact a label and a value.');
      return;
    }
    setBusy(true);
    setError(null);
    try {
      await onSubmit({ ...draft, label: draft.label.trim(), value: draft.value.trim() });
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not save the fact.');
      setBusy(false);
    }
  }

  return (
    <form onSubmit={(event) => void handleSubmit(event)} className="space-y-3">
      <div className="grid gap-3 sm:grid-cols-[minmax(0,1fr)_140px]">
        <div className="space-y-1.5">
          <Label htmlFor={`${idPrefix}-label`}>Label</Label>
          <Input
            id={`${idPrefix}-label`}
            value={draft.label}
            maxLength={120}
            onChange={(event) => setDraft({ ...draft, label: event.target.value })}
            placeholder="e.g. Notice period"
            autoFocus
          />
        </div>
        <div className="space-y-1.5">
          <Label htmlFor={`${idPrefix}-kind`}>Kind</Label>
          <Select
            id={`${idPrefix}-kind`}
            value={draft.kind}
            onChange={(event) => setDraft({ ...draft, kind: event.target.value as Draft['kind'] })}
          >
            <option value="fact">Fact</option>
            <option value="story">Story</option>
          </Select>
        </div>
      </div>
      <div className="space-y-1.5">
        <Label htmlFor={`${idPrefix}-value`}>{draft.kind === 'story' ? 'Story' : 'Value'}</Label>
        {draft.kind === 'story' ? (
          <Textarea
            id={`${idPrefix}-value`}
            rows={4}
            maxLength={2000}
            value={draft.value}
            onChange={(event) => setDraft({ ...draft, value: event.target.value })}
            placeholder="A project, result or moment the AI can use in written answers."
          />
        ) : (
          <Input
            id={`${idPrefix}-value`}
            value={draft.value}
            maxLength={2000}
            onChange={(event) => setDraft({ ...draft, value: event.target.value })}
            placeholder="e.g. 30 days"
          />
        )}
      </div>
      <label className="flex cursor-pointer items-start gap-2 text-[13px] text-foreground">
        <input
          type="checkbox"
          checked={draft.sensitive}
          onChange={(event) => setDraft({ ...draft, sensitive: event.target.checked })}
          className="mt-0.5 size-4 accent-[var(--color-accent)]"
        />
        <span>
          Sensitive
          <span className="block text-xs text-muted-foreground">
            Never sent to the AI. Still filled where a form asks for exactly this.
          </span>
        </span>
      </label>
      <FormError message={error} />
      <div className="flex flex-wrap gap-2">
        <Button type="submit" size="sm" disabled={busy}>
          {busy && <LoaderCircle className="animate-spin" aria-hidden="true" />}
          {submitLabel}
        </Button>
        <Button type="button" size="sm" variant="ghost" onClick={onCancel} disabled={busy}>
          Cancel
        </Button>
      </div>
    </form>
  );
}

export function FactsTab() {
  const { items: facts, setItems: setFacts, loading, error, reload } = useList(api.facts);
  const [filter, setFilter] = useState<Filter>('all');
  const [adding, setAdding] = useState(false);
  const [editingId, setEditingId] = useState<string | null>(null);
  const [busyId, setBusyId] = useState<string | null>(null);
  const [mutationError, setMutationError] = useState<string | null>(null);
  const [deleteTarget, setDeleteTarget] = useState<BrainFact | null>(null);
  const [deleting, setDeleting] = useState(false);
  const [jsonOpen, setJsonOpen] = useState(false);

  const visible = facts.filter((fact) => filter === 'all' || fact.status === filter);
  const toCheck = facts.filter((fact) => fact.status === 'suggested').length;

  const groups = useMemo(() => {
    const byName = new Map<string, BrainFact[]>();
    for (const fact of visible) {
      const name = groupName(fact);
      byName.set(name, [...(byName.get(name) ?? []), fact]);
    }
    return [...byName.entries()].sort(([a], [b]) => (a === OWN ? -1 : b === OWN ? 1 : a.localeCompare(b)));
  }, [visible]);

  function replace(updated: BrainFact) {
    setFacts((current) =>
      updated.status === 'rejected'
        ? current.filter((fact) => fact.id !== updated.id)
        : current.map((fact) => (fact.id === updated.id ? updated : fact)),
    );
  }

  async function change(fact: BrainFact, update: Parameters<typeof api.updateFact>[1], failure: string) {
    setBusyId(fact.id);
    setMutationError(null);
    try {
      replace(await api.updateFact(fact.id, update));
    } catch (err) {
      setMutationError(err instanceof Error ? err.message : failure);
    } finally {
      setBusyId(null);
    }
  }

  async function add(draft: Draft) {
    const input: FactInput = { label: draft.label, value: draft.value, kind: draft.kind, sensitive: draft.sensitive || null };
    const created = await api.createFact(input);
    setFacts((current) => [created, ...current]);
    setAdding(false);
  }

  async function save(fact: BrainFact, draft: Draft) {
    replace(
      await api.updateFact(fact.id, {
        label: draft.label,
        value: draft.value,
        kind: draft.kind,
        sensitive: draft.sensitive,
      }),
    );
    setEditingId(null);
  }

  async function handleDelete() {
    if (!deleteTarget) {
      return;
    }
    setDeleting(true);
    setMutationError(null);
    try {
      await api.deleteFact(deleteTarget.id);
      setFacts((current) => current.filter((fact) => fact.id !== deleteTarget.id));
    } catch (err) {
      setMutationError(err instanceof Error ? err.message : 'Could not delete the fact.');
    } finally {
      setDeleting(false);
      setDeleteTarget(null);
    }
  }

  return (
    <div>
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div className="flex flex-wrap items-center gap-2">
          <div
            className="flex w-fit items-center gap-0.5 rounded-lg border border-border bg-card p-1"
            role="group"
            aria-label="Show facts"
          >
            {filters.map((option) => (
              <button
                key={option.value}
                type="button"
                aria-pressed={filter === option.value}
                onClick={() => setFilter(option.value)}
                className={cn(
                  'cursor-pointer rounded-md px-2.5 py-1.5 text-xs font-medium outline-none transition-colors focus-visible:ring-2 focus-visible:ring-ring/50',
                  filter === option.value ? 'bg-secondary text-foreground' : 'text-muted-foreground hover:text-foreground',
                )}
              >
                {option.label}
                {option.value === 'suggested' && toCheck > 0 && ` (${toCheck})`}
              </button>
            ))}
          </div>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <Button type="button" variant="outline" onClick={() => setJsonOpen(true)}>
            <Braces aria-hidden="true" />
            Edit as JSON
          </Button>
          <Button type="button" onClick={() => setAdding(true)} disabled={adding}>
            <Plus aria-hidden="true" />
            Add fact
          </Button>
        </div>
      </div>

      <ErrorBanner message={mutationError} onDismiss={() => setMutationError(null)} />

      {adding && (
        <Card className="mt-4 px-4 py-4 sm:px-5">
          <h2 className="mb-3 text-[13px] font-semibold text-foreground">New fact</h2>
          <FactForm
            idPrefix="new-fact"
            initial={emptyDraft}
            submitLabel="Add fact"
            onSubmit={add}
            onCancel={() => setAdding(false)}
          />
        </Card>
      )}

      {error && !loading && <LoadError what="facts" error={error} onRetry={reload} />}
      {!error && loading && facts.length === 0 && <ListSkeleton />}

      {!loading && !error && facts.length === 0 && !adding && (
        <EmptyState
          icon={<Lightbulb className="size-4" aria-hidden="true" />}
          title="No facts yet"
          action={
            <Button type="button" onClick={() => setAdding(true)}>
              <Plus aria-hidden="true" />
              Add fact
            </Button>
          }
        >
          Facts are short things about you, like your notice period or current CTC, and stories the AI
          can use in written answers. They are found in the documents you upload, or you can add them.
        </EmptyState>
      )}

      {!loading && !error && facts.length > 0 && visible.length === 0 && (
        <p className="mt-4 text-[13px] text-muted-foreground">
          {filter === 'suggested' ? 'Nothing to check. Every fact is confirmed.' : 'No confirmed facts yet.'}
        </p>
      )}

      {groups.map(([name, group]) => (
        <section key={name} className="mt-4" aria-label={name}>
          <h2 className="mb-2 truncate text-xs font-medium uppercase tracking-[0.08em] text-muted-foreground">
            {name}
          </h2>
          <Card className="divide-y divide-border overflow-hidden">
            {group.map((fact) => (
              <div key={fact.id} className="px-4 py-3 sm:px-5">
                {editingId === fact.id ? (
                  <FactForm
                    idPrefix={`fact-${fact.id}`}
                    initial={{ label: fact.label, value: fact.value, kind: fact.kind, sensitive: fact.sensitive }}
                    submitLabel="Save"
                    onSubmit={(draft) => save(fact, draft)}
                    onCancel={() => setEditingId(null)}
                  />
                ) : (
                  <div className="flex flex-col gap-2 sm:flex-row sm:items-start sm:justify-between">
                    <div className="min-w-0">
                      <div className="flex flex-wrap items-center gap-1.5">
                        <span className="text-[13px] font-medium text-foreground">{fact.label}</span>
                        {fact.status === 'suggested' ? (
                          <Badge variant="warning">To check</Badge>
                        ) : (
                          <Badge variant="success">Confirmed</Badge>
                        )}
                        {fact.kind === 'story' && <Badge variant="accent">Story</Badge>}
                        {fact.sensitive && (
                          <Badge variant="outline" title="Never sent to the AI">
                            <Lock aria-hidden="true" />
                            Sensitive
                          </Badge>
                        )}
                        {fact.page !== null && <span className="text-xs text-muted-foreground">p. {fact.page}</span>}
                      </div>
                      <p
                        className={cn(
                          'mt-0.5 break-words text-[13px] text-muted-foreground',
                          fact.kind === 'story' && 'whitespace-pre-wrap',
                        )}
                      >
                        {fact.value}
                        {fact.unit && fact.unit !== 'none' && ` ${fact.unit}`}
                        {fact.period !== 'none' && ` per ${fact.period}`}
                      </p>
                    </div>
                    <div className="flex shrink-0 items-center gap-1">
                      {fact.status === 'suggested' && (
                        <>
                          <Button
                            type="button"
                            variant="outline"
                            size="sm"
                            onClick={() => void change(fact, { status: 'confirmed' }, 'Could not confirm the fact.')}
                            disabled={busyId === fact.id}
                          >
                            <Check aria-hidden="true" />
                            Confirm
                          </Button>
                          <Button
                            type="button"
                            variant="ghost"
                            size="icon-sm"
                            onClick={() => void change(fact, { status: 'rejected' }, 'Could not reject the fact.')}
                            disabled={busyId === fact.id}
                            aria-label={`Reject ${fact.label}`}
                            title="Wrong: hide it"
                          >
                            <X aria-hidden="true" />
                          </Button>
                        </>
                      )}
                      <Button
                        type="button"
                        variant="ghost"
                        size="icon-sm"
                        onClick={() =>
                          void change(fact, { sensitive: !fact.sensitive }, 'Could not change the fact.')
                        }
                        disabled={busyId === fact.id}
                        aria-label={fact.sensitive ? `Allow ${fact.label} to be sent to the AI` : `Mark ${fact.label} sensitive`}
                        aria-pressed={fact.sensitive}
                        title={fact.sensitive ? 'Sensitive: never sent to the AI' : 'Mark sensitive'}
                      >
                        {fact.sensitive ? <Lock aria-hidden="true" /> : <LockOpen aria-hidden="true" />}
                      </Button>
                      <Button
                        type="button"
                        variant="ghost"
                        size="icon-sm"
                        onClick={() => setEditingId(fact.id)}
                        aria-label={`Edit ${fact.label}`}
                        title="Edit"
                      >
                        <Pencil aria-hidden="true" />
                      </Button>
                      <Button
                        type="button"
                        variant="ghost"
                        size="icon-sm"
                        onClick={() => setDeleteTarget(fact)}
                        aria-label={`Delete ${fact.label}`}
                        title="Delete"
                        className="hover:text-destructive"
                      >
                        <Trash2 aria-hidden="true" />
                      </Button>
                    </div>
                  </div>
                )}
              </div>
            ))}
          </Card>
        </section>
      ))}

      <ConfirmDialog
        open={Boolean(deleteTarget)}
        onClose={() => {
          if (!deleting) {
            setDeleteTarget(null);
          }
        }}
        onConfirm={() => void handleDelete()}
        title="Delete fact"
        description={deleteTarget ? `"${deleteTarget.label}" will be removed from your brain.` : ''}
        busy={deleting}
      />

      <JsonDialog
        open={jsonOpen}
        title="Edit facts as JSON"
        kind="facts"
        load={api.factsJson}
        submit={api.saveFactsJson}
        onClose={() => setJsonOpen(false)}
        onSaved={() => {
          setJsonOpen(false);
          reload();
        }}
      />
    </div>
  );
}
