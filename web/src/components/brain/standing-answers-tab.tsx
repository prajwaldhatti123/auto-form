import { useState, type FormEvent } from 'react';

import { Braces, LoaderCircle, MessageSquareQuote, Pencil, Plus, Trash2 } from 'lucide-react';

import { ErrorBanner, EmptyState, ListSkeleton, LoadError, useList } from '@/components/brain/shared';
import { ConfirmDialog } from '@/components/confirm-dialog';
import { FormError } from '@/components/form-error';
import { JsonDialog } from '@/components/json-dialog';
import { Button } from '@/components/ui/button';
import { Card } from '@/components/ui/card';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Textarea } from '@/components/ui/textarea';
import { api, type StandingAnswer } from '@/lib/api';

function AnswerForm({
  idPrefix,
  initial,
  submitLabel,
  onSubmit,
  onCancel,
}: {
  idPrefix: string;
  initial: { question: string; answer: string };
  submitLabel: string;
  onSubmit: (question: string, answer: string) => Promise<void>;
  onCancel: () => void;
}) {
  const [question, setQuestion] = useState(initial.question);
  const [answer, setAnswer] = useState(initial.answer);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!question.trim() || !answer.trim()) {
      setError('Write both the question and your answer.');
      return;
    }
    setBusy(true);
    setError(null);
    try {
      await onSubmit(question.trim(), answer.trim());
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not save the answer.');
      setBusy(false);
    }
  }

  return (
    <form onSubmit={(event) => void handleSubmit(event)} className="space-y-3">
      <div className="space-y-1.5">
        <Label htmlFor={`${idPrefix}-question`}>Question</Label>
        <Input
          id={`${idPrefix}-question`}
          value={question}
          maxLength={500}
          onChange={(event) => setQuestion(event.target.value)}
          placeholder="e.g. Are you using AI tools to fill this application?"
          autoFocus
        />
      </div>
      <div className="space-y-1.5">
        <Label htmlFor={`${idPrefix}-answer`}>Your answer</Label>
        <Textarea
          id={`${idPrefix}-answer`}
          rows={3}
          maxLength={2000}
          value={answer}
          onChange={(event) => setAnswer(event.target.value)}
          placeholder="e.g. Yes. I use it to fill forms from my own saved details, and I check every answer."
        />
      </div>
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

export function StandingAnswersTab() {
  const { items, setItems, loading, error, reload } = useList(api.standingAnswers);
  const [adding, setAdding] = useState(false);
  const [editingId, setEditingId] = useState<string | null>(null);
  const [mutationError, setMutationError] = useState<string | null>(null);
  const [deleteTarget, setDeleteTarget] = useState<StandingAnswer | null>(null);
  const [deleting, setDeleting] = useState(false);
  const [jsonOpen, setJsonOpen] = useState(false);

  async function add(question: string, answer: string) {
    const created = await api.createStandingAnswer(question, answer);
    setItems((current) => [...current, created]);
    setAdding(false);
  }

  async function save(id: string, question: string, answer: string) {
    const updated = await api.updateStandingAnswer(id, question, answer);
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
      await api.deleteStandingAnswer(deleteTarget.id);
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
          Your own answers to declaration questions. The AI never answers these for you; it only uses
          what you write here.
        </p>
        <div className="flex flex-wrap items-center gap-2">
          <Button type="button" variant="outline" onClick={() => setJsonOpen(true)}>
            <Braces aria-hidden="true" />
            Edit as JSON
          </Button>
          <Button type="button" onClick={() => setAdding(true)} disabled={adding}>
            <Plus aria-hidden="true" />
            Add answer
          </Button>
        </div>
      </div>

      <ErrorBanner message={mutationError} onDismiss={() => setMutationError(null)} />

      {adding && (
        <Card className="mt-4 px-4 py-4 sm:px-5">
          <h2 className="mb-3 text-[13px] font-semibold text-foreground">New standing answer</h2>
          <AnswerForm
            idPrefix="new-standing"
            initial={{ question: '', answer: '' }}
            submitLabel="Add answer"
            onSubmit={add}
            onCancel={() => setAdding(false)}
          />
        </Card>
      )}

      {error && !loading && <LoadError what="standing answers" error={error} onRetry={reload} />}
      {!error && loading && items.length === 0 && <ListSkeleton rows={2} />}

      {!loading && !error && items.length === 0 && !adding && (
        <EmptyState
          icon={<MessageSquareQuote className="size-4" aria-hidden="true" />}
          title="No standing answers yet"
          action={
            <Button type="button" onClick={() => setAdding(true)}>
              <Plus aria-hidden="true" />
              Add answer
            </Button>
          }
        >
          <p>
            Some questions only you can answer: &ldquo;Are you using AI tools to fill this
            application?&rdquo;, &ldquo;Do you need visa sponsorship?&rdquo;, &ldquo;I confirm the
            information above is accurate&rdquo;.
          </p>
          <p className="mt-2">
            Until you save an answer here, Auto Form leaves these fields empty and lists them under
            &ldquo;needs you&rdquo; in the extension.
          </p>
        </EmptyState>
      )}

      {items.length > 0 && (
        <Card className="mt-4 divide-y divide-border overflow-hidden">
          {items.map((item) => (
            <div key={item.id} className="px-4 py-3 sm:px-5">
              {editingId === item.id ? (
                <AnswerForm
                  idPrefix={`standing-${item.id}`}
                  initial={item}
                  submitLabel="Save"
                  onSubmit={(question, answer) => save(item.id, question, answer)}
                  onCancel={() => setEditingId(null)}
                />
              ) : (
                <div className="flex items-start justify-between gap-3">
                  <div className="min-w-0">
                    <p className="break-words text-[13px] font-medium text-foreground">{item.question}</p>
                    <p className="mt-0.5 whitespace-pre-wrap break-words text-[13px] text-muted-foreground">
                      {item.answer}
                    </p>
                  </div>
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
                </div>
              )}
            </div>
          ))}
        </Card>
      )}

      <ConfirmDialog
        open={Boolean(deleteTarget)}
        onClose={() => {
          if (!deleting) {
            setDeleteTarget(null);
          }
        }}
        onConfirm={() => void handleDelete()}
        title="Delete standing answer"
        description={
          deleteTarget ? `Forms asking "${deleteTarget.question}" will be left for you to answer.` : ''
        }
        busy={deleting}
      />

      <JsonDialog
        open={jsonOpen}
        title="Edit standing answers as JSON"
        kind="standing"
        load={api.standingAnswersJson}
        submit={api.saveStandingAnswersJson}
        onClose={() => setJsonOpen(false)}
        onSaved={() => {
          setJsonOpen(false);
          reload();
        }}
      />
    </div>
  );
}
