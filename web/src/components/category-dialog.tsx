import { useEffect, useState, type FormEvent } from 'react';

import { LoaderCircle, Plus, Save } from 'lucide-react';

import { Modal } from '@/components/modal';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Textarea } from '@/components/ui/textarea';
import { api, type CategoryDetail, type CategorySummary } from '@/lib/api';

type CategoryDialogProps = {
  open: boolean;
  mode: 'create' | 'edit';
  category: CategorySummary | null;
  onClose: () => void;
  onSaved: (category: CategoryDetail) => void;
};

export function CategoryDialog({
  open,
  mode,
  category,
  onClose,
  onSaved,
}: CategoryDialogProps) {
  const [name, setName] = useState('');
  const [description, setDescription] = useState('');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!open) {
      return;
    }
    setName(mode === 'edit' && category ? category.name : '');
    setDescription(mode === 'edit' && category ? category.description : '');
    setError(null);
    setBusy(false);
  }, [open, mode, category]);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const trimmedName = name.trim();

    if (!trimmedName || busy) {
      return;
    }

    setBusy(true);
    setError(null);

    try {
      const response =
        mode === 'create'
          ? await api.createCategory({ name: trimmedName, description })
          : await api.updateCategory(category ? category.id : '', {
              name: trimmedName,
              description,
            });
      onSaved(response);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not save the category.');
    } finally {
      setBusy(false);
    }
  }

  return (
    <Modal
      open={open}
      onClose={onClose}
      title={mode === 'create' ? 'New category' : 'Edit category'}
      description="Use categories for purpose-specific fields like job applications, visa applications, or tax filing."
      disableClose={busy}
      className="max-w-md"
      footer={
        <>
          <Button type="button" variant="outline" onClick={onClose} disabled={busy}>
            Cancel
          </Button>
          <Button type="submit" form="category-form" disabled={!name.trim() || busy}>
            {busy ? (
              <LoaderCircle className="animate-spin" aria-hidden="true" />
            ) : mode === 'create' ? (
              <Plus aria-hidden="true" />
            ) : (
              <Save aria-hidden="true" />
            )}
            {busy ? 'Saving…' : mode === 'create' ? 'Create category' : 'Save category'}
          </Button>
        </>
      }
    >
      <form id="category-form" onSubmit={handleSubmit} className="space-y-4" noValidate>
        <div className="space-y-1.5">
          <Label htmlFor="category-name">Name</Label>
          <Input
            id="category-name"
            value={name}
            onChange={(event) => setName(event.target.value)}
            placeholder="e.g. Job application"
            maxLength={60}
            disabled={busy}
            autoFocus
          />
        </div>

        <div className="space-y-1.5">
          <Label htmlFor="category-description">Description (optional)</Label>
          <Textarea
            id="category-description"
            value={description}
            onChange={(event) => setDescription(event.target.value)}
            rows={3}
            maxLength={240}
            placeholder="What is this category used for?"
            disabled={busy}
          />
        </div>

        {error && (
          <p
            role="alert"
            className="rounded-lg border border-destructive/25 bg-destructive/5 px-3 py-2 text-xs leading-relaxed text-destructive"
          >
            {error}
          </p>
        )}
      </form>
    </Modal>
  );
}
