import { useMemo, useState, type FormEvent } from 'react';

import { Braces, Check, History, LoaderCircle, Pencil, Repeat, Trash2 } from 'lucide-react';

import { ErrorBanner, EmptyState, ListSkeleton, LoadError, useList } from '@/components/brain/shared';
import { ConfirmDialog } from '@/components/confirm-dialog';
import { FormError } from '@/components/form-error';
import { JsonDialog } from '@/components/json-dialog';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Card } from '@/components/ui/card';
import { Label } from '@/components/ui/label';
import { Textarea } from '@/components/ui/textarea';
import { api, type PastAnswer } from '@/lib/api';
import { formatDate } from '@/lib/format';

const NO_COMPANY = 'Company not known';

function EditAnswer({
  item,
  onSave,
  onCancel,
}: {
  item: PastAnswer;
  onSave: (answer: string) => Promise<void>;
  onCancel: () => void;
}) {
  const [answer, setAnswer] = useState(item.answer);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!answer.trim()) {
      setError('The answer cannot be empty. Delete it instead.');
      return;
    }
    setBusy(true);
    setError(null);
    try {
      await onSave(answer.trim());
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not save the answer.');
      setBusy(false);
    }
  }

  return (
    <form onSubmit={(event) => void handleSubmit(event)} className="mt-2 space-y-2">
      <Label htmlFor={`past-${item.id}`} className="sr-only">
        Answer
      </Label>
      <Textarea
        id={`past-${item.id}`}
        rows={5}
        maxLength={5000}
        value={answer}
        onChange={(event) => setAnswer(event.target.value)}
        autoFocus
      />
      <FormError message={error} />
      <div className="flex flex-wrap gap-2">
        <Button type="submit" size="sm" disabled={busy}>
          {busy && <LoaderCircle className="animate-spin" aria-hidden="true" />}
          Save
        </Button>
        <Button type="button" size="sm" variant="ghost" onClick={onCancel} disabled={busy}>
          Cancel
        </Button>
      </div>
    </form>
  );
}

export function PastAnswersTab() {
  const { items, setItems, loading, error, reload } = useList(api.pastAnswers);
  const [editingId, setEditingId] = useState<string | null>(null);
  const [mutationError, setMutationError] = useState<string | null>(null);
  const [deleteTarget, setDeleteTarget] = useState<PastAnswer | null>(null);
  const [deleting, setDeleting] = useState(false);
  const [jsonOpen, setJsonOpen] = useState(false);
  const [savingAlways, setSavingAlways] = useState<string | null>(null);
  const [madeAlways, setMadeAlways] = useState<Set<string>>(new Set());

  async function alwaysAnswer(item: PastAnswer) {
    setSavingAlways(item.id);
    setMutationError(null);
    try {
      await api.createStandingAnswer(item.question, item.answer);
      setMadeAlways((current) => new Set(current).add(item.id));
    } catch (err) {
      setMutationError(err instanceof Error ? err.message : 'Could not save the standing answer.');
    } finally {
      setSavingAlways(null);
    }
  }

  const groups = useMemo(() => {
    const byCompany = new Map<string, PastAnswer[]>();
    for (const item of items) {
      const name = item.company?.trim() || NO_COMPANY;
      byCompany.set(name, [...(byCompany.get(name) ?? []), item]);
    }
    return [...byCompany.entries()];
  }, [items]);

  async function save(id: string, answer: string) {
    const updated = await api.updatePastAnswer(id, answer);
    setItems((current) => current.map((item) => (item.id === id ? updated : item)));
    setEditingId(null);
  }

  async function handleDelete() {
    if (!deleteTarget) {
      return;
    }
    setDeleting(true);
    setMutationError(null);
    try {
      await api.deletePastAnswer(deleteTarget.id);
      setItems((current) => current.filter((item) => item.id !== deleteTarget.id));
    } catch (err) {
      setMutationError(err instanceof Error ? err.message : 'Could not delete the answer.');
    } finally {
      setDeleting(false);
      setDeleteTarget(null);
    }
  }

  return (
    <div>
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <p className="max-w-xl text-xs leading-relaxed text-muted-foreground">
          What you sent on forms you submitted, saved by the extension. Answers you gave yourself fill
          the same question next time; written answers teach the AI your tone. Questions like visa
          sponsorship are never filled on their own: use <span className="font-medium text-foreground">Always answer this way</span> for those. Only you see your past answers.
        </p>
        <Button type="button" variant="outline" onClick={() => setJsonOpen(true)} disabled={items.length === 0}>
          <Braces aria-hidden="true" />
          Edit as JSON
        </Button>
      </div>

      <ErrorBanner message={mutationError} onDismiss={() => setMutationError(null)} />

      {error && !loading && <LoadError what="past answers" error={error} onRetry={reload} />}
      {!error && loading && items.length === 0 && <ListSkeleton rows={2} />}

      {!loading && !error && items.length === 0 && (
        <EmptyState icon={<History className="size-4" aria-hidden="true" />} title="No past answers yet">
          When you submit a form the extension filled, the answers you typed or changed yourself and the
          final text of each written answer are saved here.
        </EmptyState>
      )}

      {groups.map(([company, group]) => (
        <section key={company} className="mt-4" aria-label={company}>
          <h2 className="mb-2 truncate text-xs font-medium uppercase tracking-[0.08em] text-muted-foreground">
            {company}
          </h2>
          <Card className="divide-y divide-border overflow-hidden">
            {group.map((item) => (
              <div key={item.id} className="px-4 py-3 sm:px-5">
                <div className="flex items-start justify-between gap-3">
                  <div className="min-w-0">
                    <p className="break-words text-[13px] font-medium text-foreground">{item.question}</p>
                    <div className="mt-0.5 flex flex-wrap items-center gap-1.5 text-xs text-muted-foreground">
                      {item.role && <span>{item.role}</span>}
                      {item.role && <span aria-hidden="true">·</span>}
                      <span>{formatDate(item.createdAt)}</span>
                      {item.source === 'typed' ? (
                        <Badge variant="outline">You answered</Badge>
                      ) : (
                        <Badge variant="outline">Written by AI</Badge>
                      )}
                      {item.source === 'written' && item.editedByUser && <Badge variant="accent">Edited by you</Badge>}
                    </div>
                  </div>
                  {editingId !== item.id && (
                    <div className="flex shrink-0 items-center gap-1">
                      <Button
                        type="button"
                        variant="ghost"
                        size="icon-sm"
                        onClick={() => setEditingId(item.id)}
                        aria-label={`Edit answer to ${item.question}`}
                        title="Edit"
                      >
                        <Pencil aria-hidden="true" />
                      </Button>
                      <Button
                        type="button"
                        variant="ghost"
                        size="icon-sm"
                        onClick={() => setDeleteTarget(item)}
                        aria-label={`Delete answer to ${item.question}`}
                        title="Delete"
                        className="hover:text-destructive"
                      >
                        <Trash2 aria-hidden="true" />
                      </Button>
                    </div>
                  )}
                </div>
                {editingId === item.id ? (
                  <EditAnswer item={item} onSave={(answer) => save(item.id, answer)} onCancel={() => setEditingId(null)} />
                ) : (
                  <>
                    <p className="mt-2 whitespace-pre-wrap break-words text-[13px] leading-relaxed text-foreground/90">
                      {item.answer}
                    </p>
                    {item.source === 'typed' && (
                      <div className="mt-2">
                        {madeAlways.has(item.id) ? (
                          <p className="inline-flex items-center gap-1.5 text-xs text-success" role="status">
                            <Check className="size-3.5" aria-hidden="true" />
                            Saved as a standing answer
                          </p>
                        ) : (
                          <Button
                            type="button"
                            size="sm"
                            variant="outline"
                            disabled={savingAlways === item.id}
                            onClick={() => void alwaysAnswer(item)}
                            aria-label={`Always answer "${item.question}" with "${item.answer}"`}
                          >
                            {savingAlways === item.id ? (
                              <LoaderCircle className="animate-spin" aria-hidden="true" />
                            ) : (
                              <Repeat aria-hidden="true" />
                            )}
                            Always answer this way
                          </Button>
                        )}
                      </div>
                    )}
                  </>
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
        title="Delete past answer"
        description="The AI will no longer use this answer as an example."
        busy={deleting}
      />

      <JsonDialog
        open={jsonOpen}
        title="Edit past answers as JSON"
        kind="past"
        load={api.pastAnswersJson}
        submit={api.savePastAnswersJson}
        onClose={() => setJsonOpen(false)}
        onSaved={() => {
          setJsonOpen(false);
          reload();
        }}
      />
    </div>
  );
}
