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
  fields: FieldDescriptor[];
}

export type FillStatus = 'filled' | 'not_found' | 'unsupported' | 'failed';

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

export type RuntimeMessage =
  | { type: 'AUTO_FORM_SCAN_AND_FILL'; categoryId?: string | null }
  | { type: 'AUTO_FORM_SCAN' }
  | { type: 'AUTO_FORM_APPLY'; fills: FillSuggestion[] };
