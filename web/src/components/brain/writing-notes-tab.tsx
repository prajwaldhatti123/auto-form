import { useEffect, useState, type FormEvent } from 'react';

import { Check, LoaderCircle } from 'lucide-react';

import { LoadError } from '@/components/brain/shared';
import { FormError } from '@/components/form-error';
import { Button } from '@/components/ui/button';
import { Card } from '@/components/ui/card';
import { Label } from '@/components/ui/label';
import { Skeleton } from '@/components/ui/skeleton';
import { Textarea } from '@/components/ui/textarea';
import { api } from '@/lib/api';
import { cn } from '@/lib/utils';

const LIMIT = 2000;

export function WritingNotesTab() {
  const [notes, setNotes] = useState('');
  const [saved, setSaved] = useState('');
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [reloadKey, setReloadKey] = useState(0);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [justSaved, setJustSaved] = useState(false);

  useEffect(() => {
    let ignore = false;
    setLoading(true);
    setLoadError(null);
    api
      .writingNotes()
      .then((response) => {
        if (!ignore) {
          setNotes(response.notes);
          setSaved(response.notes);
        }
      })
      .catch((err: unknown) => {
        if (!ignore) {
          setLoadError(err instanceof Error ? err.message : 'Could not load your notes.');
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

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setBusy(true);
    setError(null);
    try {
      const response = await api.saveWritingNotes(notes.trim());
      setNotes(response.notes);
      setSaved(response.notes);
      setJustSaved(true);
      window.setTimeout(() => setJustSaved(false), 2500);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not save your notes.');
    } finally {
      setBusy(false);
    }
  }

  if (loadError && !loading) {
    return <LoadError what="your writing notes" error={loadError} onRetry={() => setReloadKey((key) => key + 1)} />;
  }

  const changed = notes.trim() !== saved;
  const nearLimit = notes.length > LIMIT * 0.9;

  return (
    <Card className="px-4 py-4 sm:px-5">
      <form onSubmit={(event) => void handleSubmit(event)} className="space-y-3">
        <div className="space-y-1.5">
          <Label htmlFor="writing-notes">How should your answers sound?</Label>
          <p id="writing-notes-help" className="text-xs leading-relaxed text-muted-foreground">
            The AI follows these when it writes answers for you. For example: &ldquo;Keep it short. I&apos;m
            based in Pune and open to hybrid. Mention my open-source work when it fits.&rdquo; Only you see
            your notes.
          </p>
          {loading ? (
            <Skeleton className="h-32 w-full" />
          ) : (
            <Textarea
              id="writing-notes"
              rows={7}
              maxLength={LIMIT}
              value={notes}
              onChange={(event) => setNotes(event.target.value)}
              aria-describedby="writing-notes-help writing-notes-count"
              disabled={busy}
            />
          )}
          <p
            id="writing-notes-count"
            className={cn('text-right text-xs', nearLimit ? 'text-warning' : 'text-muted-foreground')}
          >
            {notes.length}/{LIMIT}
          </p>
        </div>
        <FormError message={error} />
        <div className="flex items-center gap-3">
          <Button type="submit" disabled={loading || busy || !changed}>
            {busy && <LoaderCircle className="animate-spin" aria-hidden="true" />}
            Save notes
          </Button>
          <span aria-live="polite" className="flex items-center gap-1 text-xs text-success">
            {justSaved && (
              <>
                <Check className="size-3.5" aria-hidden="true" />
                Saved
              </>
            )}
          </span>
        </div>
      </form>
    </Card>
  );
}
