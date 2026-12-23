import type { components } from './api-types';
import type { UploadPurpose } from './uploads';

export type FieldDescriptor = components['schemas']['FieldDescriptor'];
export type FillSuggestion = components['schemas']['FillSuggestion'];
export type FillRequest = components['schemas']['FillRequest'];
export type FillResponse = components['schemas']['FillResponse'];
export type Account = components['schemas']['AccountResponse'];
export type TokenResponse = components['schemas']['TokenResponse'];
export type CategorySummary = components['schemas']['CategorySummary'];
export type NeedsYou = components['schemas']['NeedsYou'];
export type AnswersRequest = components['schemas']['AnswersRequest'];
export type DataSourceSummary = components['schemas']['DataSourceSummary'];

/** A file upload field on the page. Handled by the extension only; never sent to the app. */
export interface UploadField {
  id: string;
  label: string;
  purpose: UploadPurpose;
  accept: string | null;
  /** A file is already attached, so it is left alone. */
  hasFile: boolean;
}

/** A document from the Brain chosen in the popup. */
export interface ChosenFile {
  id: string;
  name: string;
  filename: string;
  contentType: string | null;
}

export interface ChosenFiles {
  resume: ChosenFile | null;
  coverLetter: ChosenFile | null;
}

/** File bytes sent to the page, base64 because extension messages are JSON. */
export interface AttachFile {
  id: string;
  filename: string;
  contentType: string | null;
  base64: string;
}

export type AttachStatus = 'attached' | 'kept' | 'needs' | 'failed';

export interface AttachResult {
  id: string;
  status: AttachStatus;
  fileName?: string;
  message?: string;
}

export interface ScanResult {
  url: string;
  title: string;
  pageHeading: string | null;
  fields: FieldDescriptor[];
  uploads: UploadField[];
}

export type FillStatus = 'filled' | 'not_found' | 'unsupported' | 'failed' | 'skipped_has_value';

export interface FieldFillResult {
  id: string;
  status: FillStatus;
  value?: string;
  message?: string;
}

export interface ApplyResult {
  results: FieldFillResult[];
  filled: number;
  skipped: number;
}

export type ScanAndFillResult =
  | { ok: true; scan: ScanResult; response: FillResponse; apply: ApplyResult; attach?: AttachResult[] }
  | { ok: false; error: string };

/** The last fill, kept in session storage so reopening the popup shows it again. */
export interface LastResult {
  url: string;
  at: number;
  /** Missing while the fill is still running. */
  result?: ScanAndFillResult;
  running?: boolean;
}

export type RuntimeMessage =
  | { type: 'AUTO_FORM_SCAN_AND_FILL'; categoryId?: string | null; context?: string; files?: ChosenFiles }
  | { type: 'AUTO_FORM_SCAN' }
  | {
      type: 'AUTO_FORM_APPLY';
      fills: FillSuggestion[];
      needsYou?: NeedsYou[];
      meta?: { company: string | null; role: string | null };
    }
  | { type: 'AUTO_FORM_LAST_RESULT' }
  | { type: 'AUTO_FORM_CANCEL_FILL' }
  | { type: 'AUTO_FORM_SAVE_ANSWERS'; payload: AnswersRequest }
  /** Files to attach, and upload fields to mark as needing the person. */
  | { type: 'AUTO_FORM_ATTACH'; files: AttachFile[]; needs: string[] };
