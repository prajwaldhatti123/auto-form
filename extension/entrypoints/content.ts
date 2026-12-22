import { browser } from 'wxt/browser';

import type {
  ApplyResult,
  FieldDescriptor,
  FieldFillResult,
  FillSuggestion,
  NeedsYou,
  RuntimeMessage,
  ScanResult,
} from '../lib/contracts';

const FIELD_SELECTOR = 'input, textarea, select';
const SUPPORTED_INPUT_TYPES = new Set(['text', 'email', 'tel', 'url', 'number', 'date', 'search']);
const MAX_FIELDS = 100;
const MAX_TEXT_LENGTH = 300;

type SingleField = HTMLInputElement | HTMLTextAreaElement | HTMLSelectElement;
type Entry =
  | { kind: 'single'; el: SingleField }
  | { kind: 'checkbox'; el: HTMLInputElement }
  | { kind: 'radio'; els: HTMLInputElement[]; labels: string[] };

const MARK_STYLES = {
  ai: '2px solid #2457e6',
  written: '2px solid #7c3aed',
  review: '2px solid #d97706',
  needs: '2px dashed #d64545',
} as const;

let entries = new Map<string, Entry>();
let scannedValues = new Map<string, string | null>();
let nextFieldNumber = 0;
// Written answers filled on this page, kept so the final text can be saved on submit.
// Keyed by the element, not the scan id: a rescan reuses ids for different fields.
let writtenFills = new Map<SingleField, { question: string; value: string; sent: string | null }>();
const PLACEHOLDER_OPTION = /^(|-+.*|select\b.*|choose\b.*|pick\b.*|please\b.*|none selected)$/i;
let lastMeta: { company: string | null; role: string | null } = { company: null, role: null };

function cleanText(value: string | null | undefined): string | null {
  if (!value) {
    return null;
  }
  const cleaned = value.replace(/\s+/g, ' ').trim();
  return cleaned ? cleaned.slice(0, MAX_TEXT_LENGTH) : null;
}

function isVisible(el: HTMLElement): boolean {
  if (el.hidden || el.getAttribute('aria-hidden') === 'true') {
    return false;
  }
  if ('disabled' in el && (el as HTMLInputElement).disabled) {
    return false;
  }
  const style = window.getComputedStyle(el);
  if (style.display === 'none' || style.visibility === 'hidden') {
    return false;
  }
  const rect = el.getBoundingClientRect();
  // Styled radios and checkboxes are often visually hidden but still usable via their label.
  if ((el as HTMLInputElement).type === 'radio' || (el as HTMLInputElement).type === 'checkbox') {
    return rect.width > 0 || rect.height > 0 || Boolean((el as HTMLInputElement).labels?.length);
  }
  return rect.width > 0 && rect.height > 0;
}

function textWithoutControls(node: Element): string | null {
  const clone = node.cloneNode(true) as HTMLElement;
  clone.querySelectorAll('input, select, textarea, button').forEach((child) => child.remove());
  return cleanText(clone.textContent);
}

function textOfIds(ids: string | null): string | null {
  if (!ids) {
    return null;
  }
  return cleanText(
    ids
      .split(/\s+/)
      .map((id) => document.getElementById(id)?.textContent ?? '')
      .join(' '),
  );
}

function getLabel(el: HTMLInputElement | HTMLTextAreaElement | HTMLSelectElement): string | null {
  const firstLabel = el.labels?.[0];
  if (firstLabel) {
    const text = textWithoutControls(firstLabel);
    if (text) {
      return text;
    }
  }
  const labelledBy = textOfIds(el.getAttribute('aria-labelledby'));
  if (labelledBy) {
    return labelledBy;
  }
  const parentLabel = el.closest('label');
  return parentLabel ? textWithoutControls(parentLabel) : null;
}

function helpText(el: Element): string | null {
  return textOfIds(el.getAttribute('aria-describedby'));
}

function commonParent(nodes: Element[]): Element | null {
  let parent = nodes[0]?.parentElement ?? null;
  while (parent && !nodes.every((node) => parent!.contains(node))) {
    parent = parent.parentElement;
  }
  return parent;
}

function radioQuestion(radios: HTMLInputElement[]): string | null {
  const first = radios[0];
  if (!first) {
    return null;
  }
  const fieldset = first.closest('fieldset');
  const legend = fieldset?.querySelector('legend');
  if (legend && radios.every((radio) => fieldset!.contains(radio))) {
    const text = cleanText(legend.textContent);
    if (text) {
      return text;
    }
  }
  const group = first.closest('[role="radiogroup"]');
  if (group) {
    const text =
      textOfIds(group.getAttribute('aria-labelledby')) ?? cleanText(group.getAttribute('aria-label'));
    if (text) {
      return text;
    }
  }
  // Otherwise the text just before the group, such as a heading or a label-like div.
  let container = commonParent(radios);
  for (let depth = 0; container && depth < 3; depth += 1) {
    let sibling = container.previousElementSibling;
    while (sibling) {
      const text = textWithoutControls(sibling);
      if (text) {
        return text;
      }
      sibling = sibling.previousElementSibling;
    }
    container = container.parentElement;
  }
  return cleanText(first.name.replace(/[_-]+/g, ' '));
}

function radioLabel(radio: HTMLInputElement): string {
  return getLabel(radio) ?? cleanText(radio.value) ?? '';
}

function currentValueOf(entry: Entry): string | null {
  if (entry.kind === 'radio') {
    const index = entry.els.findIndex((radio) => radio.checked);
    return entry.labels[index] ?? null;
  }
  if (entry.kind === 'checkbox') {
    return entry.el.checked ? 'checked' : null;
  }
  const el = entry.el;
  if (el instanceof HTMLSelectElement) {
    // "Select country" shown first is a placeholder, not an answer the user gave.
    const option = el.options[el.selectedIndex];
    if (!option || option.disabled || option.value === '') {
      return null;
    }
    if (el.selectedIndex === 0 && !option.defaultSelected && PLACEHOLDER_OPTION.test(option.text.trim())) {
      return null;
    }
  }
  return cleanText(el.value);
}

function numberAttr(el: Element, name: string): string | null {
  const value = el.getAttribute(name);
  return value === null || value === '' ? null : value;
}

function describeSingle(id: string, el: SingleField): FieldDescriptor {
  const input = el instanceof HTMLInputElement ? el : null;
  const select = el instanceof HTMLSelectElement ? el : null;
  const sized = el instanceof HTMLSelectElement ? null : el;
  return {
    id,
    tag: el.tagName.toLowerCase() as 'input' | 'textarea' | 'select',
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
          .filter((option) => option.value !== '' || cleanText(option.text) === null)
          .map((option) => cleanText(option.text) ?? '')
          .filter(Boolean)
      : [],
    maxLength: sized && sized.maxLength > 0 ? sized.maxLength : null,
    minLength: sized && sized.minLength > 0 ? sized.minLength : null,
    pattern: input ? numberAttr(input, 'pattern') : null,
    min: input ? numberAttr(input, 'min') : null,
    max: input ? numberAttr(input, 'max') : null,
    step: input ? numberAttr(input, 'step') : null,
    helpText: helpText(el),
    currentValue: currentValueOf({ kind: 'single', el }),
  };
}

function scanFields(): ScanResult {
  entries = new Map();
  scannedValues = new Map();
  nextFieldNumber = 0;
  const descriptors: FieldDescriptor[] = [];
  const seenRadioGroups = new Set<string>();

  for (const el of Array.from(document.querySelectorAll<HTMLElement>(FIELD_SELECTOR))) {
    if (descriptors.length >= MAX_FIELDS) {
      break;
    }
    if (!isVisible(el)) {
      continue;
    }
    const id = `af-${nextFieldNumber}`;
    let descriptor: FieldDescriptor | null = null;
    let entry: Entry | null = null;

    if (el instanceof HTMLInputElement && el.type === 'radio') {
      const root: ParentNode = el.form ?? document;
      const groupKey = `${el.form ? 'f' : 'd'}:${el.name || id}`;
      if (seenRadioGroups.has(groupKey)) {
        continue;
      }
      seenRadioGroups.add(groupKey);
      const radios = el.name
        ? Array.from(root.querySelectorAll<HTMLInputElement>('input[type="radio"]')).filter(
            (radio) => radio.name === el.name && isVisible(radio),
          )
        : [el];
      const labels = radios.map(radioLabel);
      entry = { kind: 'radio', els: radios, labels };
      descriptor = {
        id,
        tag: 'radio_group',
        type: 'radio',
        name: el.name || null,
        inputId: null,
        label: radioQuestion(radios),
        placeholder: null,
        ariaLabel: null,
        autocomplete: null,
        required: radios.some((radio) => radio.required),
        options: labels.filter(Boolean),
        helpText: helpText(el),
        currentValue: currentValueOf(entry),
      };
    } else if (el instanceof HTMLInputElement && el.type === 'checkbox') {
      entry = { kind: 'checkbox', el };
      descriptor = {
        id,
        tag: 'checkbox',
        type: 'checkbox',
        name: el.getAttribute('name'),
        inputId: el.id || null,
        label: getLabel(el),
        placeholder: null,
        ariaLabel: cleanText(el.getAttribute('aria-label')),
        autocomplete: null,
        required: el.required,
        options: [],
        helpText: helpText(el),
        currentValue: currentValueOf(entry),
      };
    } else if (
      el instanceof HTMLTextAreaElement ||
      el instanceof HTMLSelectElement ||
      (el instanceof HTMLInputElement && SUPPORTED_INPUT_TYPES.has((el.type || 'text').toLowerCase()))
    ) {
      entry = { kind: 'single', el: el as SingleField };
      descriptor = describeSingle(id, el as SingleField);
    }

    if (descriptor && entry) {
      nextFieldNumber += 1;
      entries.set(id, entry);
      scannedValues.set(id, descriptor.currentValue ?? null);
      descriptors.push(descriptor);
    }
  }

  const heading = Array.from(document.querySelectorAll('h1')).find((h) => isVisible(h as HTMLElement));
  return {
    url: window.location.href,
    title: document.title,
    pageHeading: cleanText(heading?.textContent) ?? null,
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
      new InputEvent('input', { bubbles: true, composed: true, inputType: 'insertText', data: value }),
    );
  } catch {
    el.dispatchEvent(new Event('input', { bubbles: true, composed: true }));
  }
  el.dispatchEvent(new Event('change', { bubbles: true }));
}

function fillSingle(el: SingleField, value: string): FieldFillResult['status'] {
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

function fillEntry(entry: Entry, value: string): FieldFillResult['status'] {
  if (entry.kind === 'radio') {
    const wanted = value.trim().toLowerCase();
    const radio = entry.els[entry.labels.findIndex((label) => label.toLowerCase() === wanted)];
    if (!radio) {
      return 'failed';
    }
    radio.click();
    return radio.checked ? 'filled' : 'failed';
  }
  if (entry.kind === 'checkbox') {
    const wanted = value === 'checked';
    if (entry.el.checked !== wanted) {
      entry.el.click();
    }
    return entry.el.checked === wanted ? 'filled' : 'failed';
  }
  return fillSingle(entry.el, value);
}

function markTargets(entry: Entry): HTMLElement[] {
  if (entry.kind === 'radio') {
    const container = entry.els[0]?.closest('fieldset') ?? commonParent(entry.els);
    return container instanceof HTMLElement ? [container] : entry.els;
  }
  return [entry.el];
}

function mark(entry: Entry, style: string): void {
  for (const target of markTargets(entry)) {
    target.style.outline = style;
    target.style.outlineOffset = '2px';
    target.addEventListener(
      'input',
      () => {
        target.style.outline = '';
        target.style.outlineOffset = '';
      },
      { once: true },
    );
  }
}

function styleFor(fill: FillSuggestion): string | null {
  if (fill.needsReview) {
    return MARK_STYLES.review;
  }
  if (fill.kind === 'written') {
    return MARK_STYLES.written;
  }
  if (fill.kind === 'fact' || fill.kind === 'converted' || fill.kind === 'declaration') {
    return MARK_STYLES.ai;
  }
  return null;
}

function questionOf(id: string): string {
  const entry = entries.get(id);
  if (!entry) {
    return id;
  }
  if (entry.kind === 'radio') {
    return radioQuestion(entry.els) ?? id;
  }
  return getLabel(entry.el) ?? cleanText(entry.el.getAttribute('placeholder')) ?? id;
}

function applyFills(
  fills: FillSuggestion[],
  needsYou: NeedsYou[],
  meta: { company: string | null; role: string | null },
): ApplyResult {
  const results: FieldFillResult[] = [];
  let filled = 0;
  let skipped = 0;
  lastMeta = meta;

  for (const fill of fills) {
    const entry = entries.get(fill.id);
    const connected =
      entry && (entry.kind === 'radio' ? entry.els.every((el) => el.isConnected) : entry.el.isConnected);
    if (!entry || !connected) {
      results.push({ id: fill.id, status: 'not_found', value: fill.value });
      skipped += 1;
      continue;
    }
    // The person may have typed while the AI was working: their value wins.
    if (currentValueOf(entry) !== (scannedValues.get(fill.id) ?? null)) {
      results.push({ id: fill.id, status: 'skipped_has_value', value: fill.value });
      skipped += 1;
      continue;
    }
    if (entry.kind !== 'radio' && (entry.el.disabled || ('readOnly' in entry.el && entry.el.readOnly))) {
      results.push({ id: fill.id, status: 'unsupported', value: fill.value, message: 'Field is disabled or read-only.' });
      skipped += 1;
      continue;
    }

    const status = fillEntry(entry, fill.value);
    if (status === 'filled') {
      filled += 1;
      const style = styleFor(fill);
      if (style) {
        mark(entry, style);
      }
      if (fill.kind === 'written' && entry.kind === 'single') {
        writtenFills.set(entry.el, { question: questionOf(fill.id), value: fill.value, sent: null });
      }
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

  for (const item of needsYou) {
    const entry = entries.get(item.id);
    if (entry) {
      mark(entry, MARK_STYLES.needs);
    }
  }
  return { results, filled, skipped };
}

function saveWrittenAnswers(form: HTMLFormElement | null): void {
  if (writtenFills.size === 0) {
    return;
  }
  // Only the form being submitted: a header search box submitting must not save the application.
  const answers = Array.from(writtenFills.entries()).flatMap(([el, written]) => {
    if (!el.isConnected || (form && !form.contains(el)) || (!form && el.form)) {
      return [];
    }
    const answer = el.value.trim();
    if (!answer || answer === written.sent) {
      return [];
    }
    // Not cleared: if the page's validation stops this submit, the next one saves the final text,
    // and the server keeps one answer per page and question.
    written.sent = answer;
    return [{ question: written.question, answer, edited: answer !== written.value.trim() }];
  });
  if (answers.length === 0) {
    return;
  }
  void browser.runtime
    .sendMessage({
      type: 'AUTO_FORM_SAVE_ANSWERS',
      payload: { url: window.location.href, company: lastMeta.company, role: lastMeta.role, answers },
    } satisfies RuntimeMessage)
    .catch(() => {
      // Saving past answers is best effort; the form submits either way.
    });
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

    document.addEventListener(
      'submit',
      (event) => saveWrittenAnswers(event.target instanceof HTMLFormElement ? event.target : null),
      true,
    );
    // Many apply buttons send the form from script, with no submit event.
    document.addEventListener(
      'click',
      (event) => {
        const target = event.target instanceof Element ? event.target : null;
        const button = target?.closest('button, input[type="submit"], [role="button"]');
        if (!button) {
          return;
        }
        const text = (button.textContent || (button as HTMLInputElement).value || '').trim();
        if (/\b(submit|apply|send)\b/i.test(text)) {
          saveWrittenAnswers(button.closest('form'));
        }
      },
      true,
    );

    browser.runtime.onMessage.addListener((message: RuntimeMessage, _sender, sendResponse) => {
      if (message?.type === 'AUTO_FORM_SCAN') {
        sendResponse(scanFields());
        return false;
      }
      if (message?.type === 'AUTO_FORM_APPLY') {
        sendResponse(applyFills(message.fills, message.needsYou ?? [], message.meta ?? { company: null, role: null }));
        return false;
      }
      return false;
    });
  },
});
