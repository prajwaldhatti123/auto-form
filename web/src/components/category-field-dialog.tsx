import { useEffect, useState, type FormEvent } from 'react';

import { LoaderCircle, Plus, Save } from 'lucide-react';
import { Link } from 'react-router-dom';

import { sourceKindMeta } from '@/components/data-icons';
import { Modal } from '@/components/modal';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Select } from '@/components/ui/select';
import { Textarea } from '@/components/ui/textarea';
import {
  api,
  type CategoryDetail,
  type CategoryField,
  type DataSource,
  type FieldType,
} from '@/lib/api';
import { FIELD_TYPE_OPTIONS, htmlInputType } from '@/lib/profile';

type CategoryFieldDialogProps = {
  open: boolean;
  mode: 'create' | 'edit';
  categoryId: string;
  categoryName: string;
  field: CategoryField | null;
  onClose: () => void;
  onSaved: (category: CategoryDetail) => void;
};

export function CategoryFieldDialog({
  open,
  mode,
  categoryId,
  categoryName,
  field,
  onClose,
  onSaved,
}: CategoryFieldDialogProps) {
  const [label, setLabel] = useState('');
  const [value, setValue] = useState('');
  const [type, setType] = useState<FieldType>('text');
  const [sourceId, setSourceId] = useState('');
  const [sources, setSources] = useState<DataSource[]>([]);
  const [sourcesLoading, setSourcesLoading] = useState(false);
  const [sourcesError, setSourcesError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!open) {
      return;
    }

    setLabel(mode === 'edit' && field ? field.label : '');
    setValue(mode === 'edit' && field ? field.value : '');
    setType(mode === 'edit' && field ? field.type : 'text');
    setSourceId(mode === 'edit' && field?.source_id ? field.source_id : '');
    setError(null);
    setBusy(false);
    setSourcesLoading(true);
    setSourcesError(null);

    let ignore = false;

    api
      .dataSources()
      .then((response) => {
        if (!ignore) {
          setSources(response.items);
        }
      })
      .catch((err: unknown) => {
        if (!ignore) {
          setSourcesError(err instanceof Error ? err.message : 'Could not load data sources.');
        }
      })
      .finally(() => {
        if (!ignore) {
          setSourcesLoading(false);
        }
      });

    return () => {
      ignore = true;
    };
  }, [open, mode, field]);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const trimmedLabel = label.trim();

    if (!trimmedLabel || busy) {
      return;
    }

    setBusy(true);
    setError(null);

    const payload = {
      label: trimmedLabel,
      value,
      type,
      source_id: sourceId || null,
    };

    try {
      const category =
        mode === 'create'
          ? await api.createCategoryField(categoryId, payload)
          : await api.updateCategoryField(categoryId, field ? field.key : '', payload);
      onSaved(category);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not save the field.');
    } finally {
      setBusy(false);
    }
  }

  return (
    <Modal
      open={open}
      onClose={onClose}
      title={mode === 'create' ? 'Add category field' : 'Edit category field'}
      description={`Fields in "${categoryName}" match before common profile fields when this category is selected.`}
      disableClose={busy}
      footer={
        <>
          <Button type="button" variant="outline" onClick={onClose} disabled={busy}>
            Cancel
          </Button>
          <Button type="submit" form="category-field-form" disabled={!label.trim() || busy}>
            {busy ? (
              <LoaderCircle className="animate-spin" aria-hidden="true" />
            ) : mode === 'create' ? (
              <Plus aria-hidden="true" />
            ) : (
              <Save aria-hidden="true" />
            )}
            {busy ? 'Saving…' : mode === 'create' ? 'Add field' : 'Save field'}
          </Button>
        </>
      }
    >
      <form id="category-field-form" onSubmit={handleSubmit} className="space-y-4" noValidate>
        <div className="space-y-1.5">
          <Label htmlFor="category-field-label">Label</Label>
          <Input
            id="category-field-label"
            value={label}
            onChange={(event) => setLabel(event.target.value)}
            placeholder="e.g. Visa type, Tax ID, GitHub handle"
            maxLength={80}
            disabled={busy}
          />
        </div>

        <div className="space-y-1.5">
          <Label htmlFor="category-field-type">Type</Label>
          <Select
            id="category-field-type"
            value={type}
            onChange={(event) => setType(event.target.value as FieldType)}
            disabled={busy}
          >
            {FIELD_TYPE_OPTIONS.map((option) => (
              <option key={option.value} value={option.value}>
                {option.label}
              </option>
            ))}
          </Select>
        </div>

        <div className="space-y-1.5">
          <Label htmlFor="category-field-value">Value</Label>
          {type === 'long_text' ? (
            <Textarea
              id="category-field-value"
              value={value}
              onChange={(event) => setValue(event.target.value)}
              rows={4}
              maxLength={5000}
              placeholder="Value to fill into matching fields"
              disabled={busy}
            />
          ) : (
            <Input
              id="category-field-value"
              type={htmlInputType(type)}
              value={value}
              onChange={(event) => setValue(event.target.value)}
              maxLength={5000}
              placeholder="Value to fill into matching fields"
              disabled={busy}
            />
          )}
        </div>

        <div className="space-y-1.5">
          <Label htmlFor="category-field-source">Linked document (optional)</Label>
          <Select
            id="category-field-source"
            value={sourceId}
            onChange={(event) => setSourceId(event.target.value)}
            disabled={busy || sourcesLoading}
          >
            <option value="">{sourcesLoading ? 'Loading documents…' : 'No linked document'}</option>
            {sources.map((source) => (
              <option key={source.id} value={source.id}>
                {source.name} · {sourceKindMeta(source.kind).label}
              </option>
            ))}
          </Select>

          {sourcesError && <p className="text-xs text-destructive">{sourcesError}</p>}

          {!sourcesLoading && !sourcesError && sources.length === 0 && (
            <p className="text-xs leading-relaxed text-muted-foreground">
              No documents uploaded yet.{' '}
              <Link
                to="/brain?tab=documents&upload=1"
                onClick={onClose}
                className="text-foreground underline-offset-4 hover:underline"
              >
                Upload one first
              </Link>
              .
            </p>
          )}

          {sources.length > 0 && (
            <p className="text-xs leading-relaxed text-muted-foreground">
              Point this field at a stored document for reference. Deleting that source clears the
              link.
            </p>
          )}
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
