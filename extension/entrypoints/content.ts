import { browser } from 'wxt/browser';

import type {
  ApplyResult,
  FieldDescriptor,
  FieldFillResult,
  FillSuggestion,
  RuntimeMessage,
  ScanResult,
} from '../lib/contracts';

const FIELD_SELECTOR = 'input, textarea, select';
const SUPPORTED_INPUT_TYPES = new Set(['text', 'email', 'tel', 'url', 'number', 'date']);
const MAX_FIELDS = 100;
const MAX_TEXT_LENGTH = 300;

let fieldElements = new Map<string, HTMLElement>();
let nextFieldNumber = 0;

type SupportedField = HTMLInputElement | HTMLTextAreaElement | HTMLSelectElement;

function cleanText(value: string | null | undefined): string | null {
  if (!value) {
    return null;
  }

  const cleaned = value.replace(/\s+/g, ' ').trim();
  return cleaned ? cleaned.slice(0, MAX_TEXT_LENGTH) : null;
}

function isSupportedField(el: HTMLElement): el is SupportedField {
  if (el instanceof HTMLInputElement) {
    return SUPPORTED_INPUT_TYPES.has((el.type || 'text').toLowerCase());
  }

  return el instanceof HTMLTextAreaElement || el instanceof HTMLSelectElement;
}

function isVisible(el: SupportedField): boolean {
  if (el.hidden || el.getAttribute('aria-hidden') === 'true' || el.disabled) {
    return false;
  }

  const style = window.getComputedStyle(el);
  if (style.display === 'none' || style.visibility === 'hidden') {
    return false;
  }

  const rect = el.getBoundingClientRect();
  return rect.width > 0 && rect.height > 0;
}

function labelText(label: HTMLLabelElement): string | null {
  const clone = label.cloneNode(true) as HTMLElement;
  clone.querySelectorAll('input, select, textarea, button').forEach((node) => node.remove());
  return cleanText(clone.textContent);
}

function getLabel(el: SupportedField): string | null {
  const firstLabel = el.labels?.[0];
  if (firstLabel) {
    const text = labelText(firstLabel);
    if (text) {
      return text;
    }
  }

  const labelledBy = el.getAttribute('aria-labelledby');
  if (labelledBy) {
    const text = cleanText(
      labelledBy
        .split(/\s+/)
        .map((id) => document.getElementById(id)?.textContent ?? '')
        .join(' '),
    );
    if (text) {
      return text;
    }
  }

  const parentLabel = el.closest('label');
  return parentLabel ? labelText(parentLabel) : null;
}

function scanFields(): ScanResult {
  fieldElements = new Map();
  nextFieldNumber = 0;

  const descriptors: FieldDescriptor[] = [];
  const elements = Array.from(document.querySelectorAll<HTMLElement>(FIELD_SELECTOR));

  for (const el of elements) {
    if (descriptors.length >= MAX_FIELDS) {
      break;
    }

    if (!isSupportedField(el) || !isVisible(el)) {
      continue;
    }

    const id = `af-${nextFieldNumber++}`;
    fieldElements.set(id, el);

    const input = el instanceof HTMLInputElement ? el : null;
    const select = el instanceof HTMLSelectElement ? el : null;
    const tag = el.tagName.toLowerCase() as FieldDescriptor['tag'];

    descriptors.push({
      id,
      tag,
      type: input ? (input.type || 'text').toLowerCase() : null,
      name: el.getAttribute('name'),
      inputId: el.id || null,
      label: getLabel(el),
      placeholder: cleanText(el.getAttribute('placeholder')),
      ariaLabel: cleanText(el.getAttribute('aria-label')),
      autocomplete: el.getAttribute('autocomplete'),
      required: el.required,
      options: select
        ? Array.from(select.options)
            .map((option) => cleanText(option.text) ?? '')
            .filter(Boolean)
        : [],
    });
  }

  return {
    url: window.location.href,
    title: document.title,
    fields: descriptors,
  };
}

function setNativeValue(el: HTMLInputElement | HTMLTextAreaElement, value: string): void {
  const prototype =
    el instanceof HTMLTextAreaElement ? HTMLTextAreaElement.prototype : HTMLInputElement.prototype;
  const setter = Object.getOwnPropertyDescriptor(prototype, 'value')?.set;

  if (setter) {
    setter.call(el, value);
    return;
  }

  el.value = value;
}

function dispatchValueEvents(el: HTMLElement, value: string): void {
  try {
    el.dispatchEvent(
      new InputEvent('input', {
        bubbles: true,
        composed: true,
        inputType: 'insertText',
        data: value,
      }),
    );
  } catch {
    el.dispatchEvent(new Event('input', { bubbles: true, composed: true }));
  }

  el.dispatchEvent(new Event('change', { bubbles: true }));
}

function fillElement(el: SupportedField, value: string): FieldFillResult['status'] {
  if (el instanceof HTMLSelectElement) {
    const options = Array.from(el.options);
    const normalized = value.trim().toLowerCase();
    const match =
      options.find((option) => option.value === value) ??
      options.find((option) => cleanText(option.text)?.toLowerCase() === normalized) ??
      options.find((option) => cleanText(option.text)?.toLowerCase().includes(normalized));

    if (!match) {
      return 'failed';
    }

    el.value = match.value;
    el.dispatchEvent(new Event('input', { bubbles: true, composed: true }));
    el.dispatchEvent(new Event('change', { bubbles: true }));
    return el.value === match.value ? 'filled' : 'failed';
  }

  setNativeValue(el, value);
  dispatchValueEvents(el, value);
  return el.value === value ? 'filled' : 'failed';
}

function applyFills(fills: FillSuggestion[]): ApplyResult {
  const results: FieldFillResult[] = [];
  let filled = 0;
  let skipped = 0;

  for (const fill of fills) {
    const el = fieldElements.get(fill.id);

    if (!el || !el.isConnected) {
      results.push({ id: fill.id, status: 'not_found', value: fill.value });
      skipped += 1;
      continue;
    }

    if (!isSupportedField(el)) {
      results.push({ id: fill.id, status: 'unsupported', value: fill.value });
      skipped += 1;
      continue;
    }

    if (el.disabled || ('readOnly' in el && el.readOnly)) {
      results.push({
        id: fill.id,
        status: 'unsupported',
        value: fill.value,
        message: 'Field is disabled or read-only.',
      });
      skipped += 1;
      continue;
    }

    const status = fillElement(el, fill.value);
    if (status === 'filled') {
      filled += 1;
    } else {
      skipped += 1;
    }

    results.push({
      id: fill.id,
      status,
      value: fill.value,
      message: status === 'failed' ? 'The page did not accept the value.' : undefined,
    });
  }

  return { results, filled, skipped };
}

export default defineContentScript({
  matches: ['<all_urls>'],
  runAt: 'document_idle',
  main() {
    const readyFlag = '__autoFormContentScriptReady__';
    const scope = window as unknown as Record<string, unknown>;
    if (scope[readyFlag]) {
      return;
    }
    scope[readyFlag] = true;

    browser.runtime.onMessage.addListener(
      (message: RuntimeMessage, _sender, sendResponse) => {
        if (message?.type === 'AUTO_FORM_SCAN') {
          sendResponse(scanFields());
          return false;
        }

        if (message?.type === 'AUTO_FORM_APPLY') {
          sendResponse(applyFills(message.fills));
          return false;
        }

        return false;
      },
    );
  },
});
