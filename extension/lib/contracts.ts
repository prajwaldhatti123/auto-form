import type { components } from './api-types';

export type FieldDescriptor = components['schemas']['FieldDescriptor'];
export type FillSuggestion = components['schemas']['FillSuggestion'];
export type FillRequest = components['schemas']['FillRequest'];
export type FillResponse = components['schemas']['FillResponse'];
export type Account = components['schemas']['AccountResponse'];
export type TokenResponse = components['schemas']['TokenResponse'];
export type CategorySummary = components['schemas']['CategorySummary'];
export type NeedsYou = components['schemas']['NeedsYou'];
export type AnswersRequest = components['schemas']['AnswersRequest'];

export interface ScanResult {
  url: string;
  title: string;
  pageHeading: string | null;
  fields: FieldDescriptor[];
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
  | { ok: true; scan: ScanResult; response: FillResponse; apply: ApplyResult }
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
  | { type: 'AUTO_FORM_SCAN_AND_FILL'; categoryId?: string | null; context?: string }
  | { type: 'AUTO_FORM_SCAN' }
  | {
      type: 'AUTO_FORM_APPLY';
      fills: FillSuggestion[];
      needsYou?: NeedsYou[];
      meta?: { company: string | null; role: string | null };
    }
  | { type: 'AUTO_FORM_LAST_RESULT' }
  | { type: 'AUTO_FORM_CANCEL_FILL' }
  | { type: 'AUTO_FORM_SAVE_ANSWERS'; payload: AnswersRequest };
