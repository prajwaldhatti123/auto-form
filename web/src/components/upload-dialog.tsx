import { useEffect, useRef, useState, type DragEvent, type FormEvent } from 'react';

import { FileText, LoaderCircle, Upload, X } from 'lucide-react';

import { Modal } from '@/components/modal';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { api, type DataSourceDetail } from '@/lib/api';
import { formatBytes } from '@/lib/format';
import { cn } from '@/lib/utils';

const ACCEPTED = ['.txt', '.md', '.csv', '.json', '.pdf', '.docx', '.jpg', '.jpeg', '.png'];
const MAX_BYTES = 10 * 1024 * 1024;

type UploadDialogProps = {
  open: boolean;
  onClose: () => void;
  onUploaded: (source: DataSourceDetail) => void;
};

export function UploadDialog({ open, onClose, onUploaded }: UploadDialogProps) {
  const inputRef = useRef<HTMLInputElement>(null);
  const [file, setFile] = useState<File | null>(null);
  const [name, setName] = useState('');
  const [dragOver, setDragOver] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (open) {
      setFile(null);
      setName('');
      setDragOver(false);
      setBusy(false);
      setError(null);
    }
  }, [open]);

  function chooseFile(candidate: File | null | undefined) {
    if (!candidate) {
      return;
    }

    const dot = candidate.name.lastIndexOf('.');
    const extension = dot >= 0 ? candidate.name.slice(dot).toLowerCase() : '';

    if (!ACCEPTED.includes(extension)) {
      setError('Unsupported file type. Use TXT, MD, CSV, JSON, PDF, DOCX, JPG or PNG.');
      return;
    }
    if (candidate.size > MAX_BYTES) {
      setError('File is larger than 10 MB.');
      return;
    }
    if (candidate.size === 0) {
      setError('The selected file is empty.');
      return;
    }

    setError(null);
    setFile(candidate);
  }

  function handleDrop(event: DragEvent<HTMLButtonElement>) {
    event.preventDefault();
    setDragOver(false);
    chooseFile(event.dataTransfer.files?.[0]);
  }

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!file || busy) {
      return;
    }

    setBusy(true);
    setError(null);

    try {
      const source = await api.uploadDataSource(file, name);
      onUploaded(source);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Upload failed.');
    } finally {
      setBusy(false);
    }
  }

  const suggestedName = file
    ? file.name.replace(/\.[^.]+$/, '').replace(/[_-]+/g, ' ')
    : 'Defaults to the file name';

  return (
    <Modal
      open={open}
      onClose={onClose}
      title="Upload document"
      description="Store a file in your workspace. Text is extracted so you can preview it later."
      disableClose={busy}
      footer={
        <>
          <Button type="button" variant="outline" onClick={onClose} disabled={busy}>
            Cancel
          </Button>
          <Button type="submit" form="upload-source-form" disabled={!file || busy}>
            {busy ? (
              <LoaderCircle className="animate-spin" aria-hidden="true" />
            ) : (
              <Upload aria-hidden="true" />
            )}
            {busy ? 'Uploading…' : 'Upload document'}
          </Button>
        </>
      }
    >
      <form id="upload-source-form" onSubmit={handleSubmit} className="space-y-4" noValidate>
        <input
          ref={inputRef}
          type="file"
          accept={ACCEPTED.join(',')}
          className="sr-only"
          onChange={(event) => {
            chooseFile(event.target.files?.[0]);
            event.target.value = '';
          }}
        />

        <button
          type="button"
          onClick={() => inputRef.current?.click()}
          onDragOver={(event) => {
            event.preventDefault();
            setDragOver(true);
          }}
          onDragLeave={() => setDragOver(false)}
          onDrop={handleDrop}
          disabled={busy}
          className={cn(
            'flex w-full flex-col items-center justify-center rounded-lg border border-dashed px-4 py-7 text-center transition-colors',
            dragOver
              ? 'border-accent bg-accent/5'
              : 'border-border hover:border-foreground/20 hover:bg-muted/50',
            busy && 'pointer-events-none opacity-60',
          )}
        >
          <span className="flex size-9 items-center justify-center rounded-lg border border-border bg-background text-muted-foreground">
            <Upload className="size-4" aria-hidden="true" />
          </span>
          <span className="mt-3 text-[13px] font-medium text-foreground">
            Click to choose a file, or drag it here
          </span>
          <span className="mt-1 text-xs text-muted-foreground">
            TXT, MD, CSV, JSON, PDF, DOCX, JPG, PNG · up to 10 MB
          </span>
        </button>

        {file && (
          <div className="flex items-center gap-3 rounded-lg border border-border bg-background px-3 py-2.5">
            <span className="flex size-8 shrink-0 items-center justify-center rounded-md border border-border bg-card text-muted-foreground">
              <FileText className="size-4" aria-hidden="true" />
            </span>
            <div className="min-w-0 flex-1">
              <p className="truncate text-[13px] font-medium text-foreground">{file.name}</p>
              <p className="text-xs text-muted-foreground">{formatBytes(file.size)}</p>
            </div>
            <Button
              type="button"
              variant="ghost"
              size="icon-sm"
              onClick={() => setFile(null)}
              disabled={busy}
              aria-label="Remove selected file"
              className="-mr-1"
            >
              <X aria-hidden="true" />
            </Button>
          </div>
        )}

        <div className="space-y-1.5">
          <Label htmlFor="upload-name">Display name (optional)</Label>
          <Input
            id="upload-name"
            value={name}
            onChange={(event) => setName(event.target.value)}
            placeholder={suggestedName}
            maxLength={120}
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
