import { useEffect, useRef, useState } from 'react';

import { Check, Copy, LoaderCircle } from 'lucide-react';

import { FormError } from '@/components/form-error';
import { Modal } from '@/components/modal';
import { Button } from '@/components/ui/button';
import { Label } from '@/components/ui/label';
import { Textarea } from '@/components/ui/textarea';
import type { JsonChange, JsonEditResult } from '@/lib/api';
import { FIELD_TYPE_LABELS } from '@/lib/profile';

type JsonDialogProps = {
  open: boolean;
  title: string;
  kind: 'profile' | 'category' | 'facts' | 'standing' | 'past';
  /** Fetches the starting text. */
  load: () => Promise<{ text: string }>;
  /** Checks the text; saves it too unless dryRun is true. */
  submit: (text: string, dryRun: boolean) => Promise<JsonEditResult>;
  saveLabel?: string;
  onClose: () => void;
  onSaved: (result: JsonEditResult) => void;
};

const changeLabels: Record<JsonChange['kind'], string> = {
  added: 'Added',
  updated: 'Changed',
  removed: 'Removed',
};

export function JsonDialog({
  open,
  title,
  kind,
  load,
  submit,
  saveLabel = 'Save changes',
  onClose,
  onSaved,
}: JsonDialogProps) {
  const [text, setText] = useState('');
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<JsonEditResult | null>(null);
  const [copied, setCopied] = useState(false);
  const editor = useRef<HTMLTextAreaElement>(null);
  const loadRef = useRef(load);
  loadRef.current = load;

  useEffect(() => {
    if (!open) {
      return;
    }
    let ignore = false;
    setText('');
    setLoading(true);
    setBusy(false);
    setError(null);
    setResult(null);
    loadRef
      .current()
      .then((response) => {
        if (!ignore) {
          setText(response.text);
        }
      })
      .catch((err: unknown) => {
        if (!ignore) {
          setError(err instanceof Error ? err.message : 'Could not load the JSON.');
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
  }, [open]);

  async function run(dryRun: boolean) {
    setBusy(true);
    setError(null);
    try {
      const response = await submit(text, dryRun);
      if (response.saved) {
        onSaved(response);
      } else {
        setResult(response);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not check the JSON.');
    } finally {
      setBusy(false);
    }
  }

  async function handleCopy() {
    try {
      await navigator.clipboard.writeText(text);
      setCopied(true);
      window.setTimeout(() => setCopied(false), 2000);
    } catch {
      // Clipboard access is unavailable on plain http:// addresses other than localhost.
      editor.current?.select();
      setError('Your browser blocked copying. The text is selected, so press Ctrl+C or Cmd+C.');
    }
  }

  function goToLine(line: number) {
    const start = text.split('\n').slice(0, line - 1).join('\n').length + (line > 1 ? 1 : 0);
    const end = text.indexOf('\n', start);
    editor.current?.focus();
    editor.current?.setSelectionRange(start, end === -1 ? text.length : end);
  }

  const ready = Boolean(result?.valid && result.changes.length > 0);

  return (
    <Modal
      open={open}
      onClose={onClose}
      title={title}
      description="Edit it here, or copy it, change it elsewhere and paste it back. Nothing is saved until you confirm."
      disableClose={busy}
      className="max-w-3xl"
      footer={
        <>
          <Button
            type="button"
            variant="outline"
            onClick={() => void handleCopy()}
            disabled={loading || !text}
            className="mr-auto"
          >
            {copied ? <Check aria-hidden="true" /> : <Copy aria-hidden="true" />}
            {copied ? 'Copied' : 'Copy'}
          </Button>
          <Button type="button" variant="ghost" onClick={onClose} disabled={busy}>
            Cancel
          </Button>
          <Button
            type="button"
            onClick={() => void run(!ready)}
            disabled={loading || busy || !text.trim()}
          >
            {busy && <LoaderCircle className="animate-spin" aria-hidden="true" />}
            {ready ? saveLabel : 'Check JSON'}
          </Button>
        </>
      }
    >
      <div className="space-y-4">
        <details className="rounded-lg border border-border bg-background px-3 py-2.5 text-xs leading-relaxed text-muted-foreground">
          <summary className="cursor-pointer font-medium text-foreground">How this works</summary>
          <ol className="mt-2 list-decimal space-y-1 pl-4">
            <li>
              Copy the JSON. The rules are included at the top under{' '}
              <code className="font-mono">_instructions</code>, so you can give it to an AI
              assistant along with your details and ask it to fill in the values.
            </li>
            <li>Paste the result back here, replacing everything.</li>
            <li>Check it. You see any mistakes, or a list of what will change, before saving.</li>
          </ol>
          {kind === 'category' ? (
            <>
              <p className="mt-2">
                Each field needs a <code className="font-mono">label</code>, a{' '}
                <code className="font-mono">type</code> and a{' '}
                <code className="font-mono">value</code>. A field you delete from the JSON is
                deleted from the category.
              </p>
              <p className="mt-1">
                Types: <code className="font-mono">{Object.keys(FIELD_TYPE_LABELS).join(', ')}</code>
              </p>
            </>
          ) : kind === 'profile' ? (
            <p className="mt-2">
              Change only the values. Profile field names are fixed, and a field you leave out keeps
              its current value.
            </p>
          ) : (
            <p className="mt-2">
              {kind === 'facts' &&
                'Each fact needs a label and a value. kind is fact or story; status is suggested, confirmed or rejected. A fact you delete from the JSON is deleted.'}
              {kind === 'standing' &&
                'Each item needs a question and an answer. An item you delete from the JSON is deleted.'}
              {kind === 'past' &&
                'You can change the answers or delete items. An item you delete from the JSON is deleted.'}{' '}
              Keep each <code className="font-mono">id</code> as it is, so the app knows which item you
              changed.
            </p>
          )}
          <p className="mt-1">
            Dates are written YYYY-MM-DD and links start with https://. Think before pasting private
            details, such as tax or passport numbers, into other tools.
          </p>
        </details>

        <div className="space-y-1.5">
          <Label htmlFor="json-text">JSON</Label>
          <Textarea
            ref={editor}
            id="json-text"
            value={text}
            onChange={(event) => {
              setText(event.target.value);
              setResult(null);
              setError(null);
            }}
            disabled={loading || busy}
            placeholder={loading ? 'Loading…' : 'Paste your JSON here'}
            rows={16}
            wrap="off"
            spellCheck={false}
            autoCapitalize="none"
            autoComplete="off"
            className="overflow-x-auto font-mono sm:text-xs sm:leading-relaxed"
          />
        </div>

        <FormError message={error} />

        <div aria-live="polite">
          {result && !result.valid && (
            <div className="rounded-lg border border-destructive/25 bg-destructive/5 px-3 py-2.5 text-xs text-destructive">
              <p className="font-medium">
                {result.errors.length === 1
                  ? 'Fix this problem, then check again:'
                  : `Fix these ${result.errors.length} problems, then check again:`}
              </p>
              <ul className="mt-1.5 max-h-40 space-y-1 overflow-y-auto">
                {result.errors.map((problem, index) => {
                  const { line } = problem;
                  return (
                    <li key={index} className="break-words">
                      {line !== null && (
                        <button
                          type="button"
                          className="mr-1 font-medium underline"
                          onClick={() => goToLine(line)}
                        >
                          Line {line}
                        </button>
                      )}
                      {problem.path && <code className="mr-1 font-mono">{problem.path}</code>}
                      {problem.message}
                    </li>
                  );
                })}
              </ul>
            </div>
          )}

          {result?.valid && (
            <div className="rounded-lg border border-success/20 bg-success/10 px-3 py-2.5 text-xs text-foreground">
              <p className="font-medium">
                {result.changes.length === 0
                  ? 'The JSON is valid, and nothing is different from what is saved.'
                  : 'The JSON is valid. Saving will make these changes:'}
              </p>
              {(['added', 'updated', 'removed'] as const).map((change) => {
                const labels = result.changes
                  .filter((item) => item.kind === change)
                  .map((item) => item.label);
                return labels.length > 0 ? (
                  <p key={change} className="mt-1 break-words">
                    <span className={change === 'removed' ? 'font-medium text-destructive' : 'font-medium'}>
                      {changeLabels[change]} ({labels.length}):
                    </span>{' '}
                    {labels.join(', ')}
                  </p>
                ) : null;
              })}
            </div>
          )}
        </div>
      </div>
    </Modal>
  );
}
