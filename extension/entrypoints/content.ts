import { browser } from 'wxt/browser';

import type {
  AnswersRequest,
  ApplyResult,
  AttachFile,
  AttachResult,
  FieldDescriptor,
  FieldFillResult,
  FillSuggestion,
  NeedsYou,
  RuntimeMessage,
  ScanResult,
  UploadField,
} from '../lib/contracts';
import { bytesFromBase64, uploadPurpose } from '../lib/uploads';

// Custom dropdowns (Greenhouse, Ashby, Workday...) are a typing box or a button with a list
// that only appears when opened; they are read and filled by opening them.
const FIELD_SELECTOR = 'input, textarea, select, [role="combobox"]:not(input), button[aria-haspopup="listbox"]';
const MAX_OPTIONS = 200;
const SUPPORTED_INPUT_TYPES = new Set(['text', 'email', 'tel', 'url', 'number', 'date', 'search']);
const MAX_FIELDS = 100;
const MAX_TEXT_LENGTH = 300;

type SingleField = HTMLInputElement | HTMLTextAreaElement | HTMLSelectElement;
type Entry =
  | { kind: 'single'; el: SingleField }
  | { kind: 'checkbox'; el: HTMLInputElement }
  | { kind: 'radio'; els: HTMLInputElement[]; labels: string[] }
  | { kind: 'combo'; el: HTMLElement; options: string[] };

// Every field scanned on this page, kept across scans (keyed by element, since a rescan
// reuses ids), so what the person typed or changed can be learned when the form is submitted.
interface Tracked {
  entry: Entry;
  question: string;
  filled: string | null;
  written: boolean;
  /** Listed under "needs you" after a fill. */
  asked: boolean;
  sent: string | null;
}

const MARK_STYLES = {
  ai: '2px solid #2457e6',
  written: '2px solid #7c3aed',
  review: '2px solid #d97706',
  needs: '2px dashed #d64545',
} as const;

let entries = new Map<string, Entry>();
let scannedValues = new Map<string, string | null>();
let nextFieldNumber = 0;
let tracked = new Map<Element, Tracked>();
// File upload fields from the last scan, by id ("up-0"...).
let uploadEntries = new Map<string, HTMLInputElement>();
const MAX_UPLOADS = 20;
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

function getLabel(el: HTMLElement & { labels?: NodeListOf<HTMLLabelElement> | null }): string | null {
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

const sleep = (ms: number) => new Promise<void>((resolve) => setTimeout(resolve, ms));

function primaryOf(entry: Entry): HTMLElement {
  return entry.kind === 'radio' ? (entry.els[0] as HTMLElement) : entry.el;
}

function isComboInput(el: Element): el is HTMLInputElement {
  return (
    el instanceof HTMLInputElement &&
    (el.getAttribute('role') === 'combobox' ||
      el.getAttribute('aria-autocomplete') === 'list' ||
      Boolean(el.closest('[role="combobox"]')))
  );
}

function comboInput(el: HTMLElement): HTMLInputElement | null {
  return el instanceof HTMLInputElement ? el : null;
}

function comboControl(el: HTMLElement): HTMLElement {
  if (!(el instanceof HTMLInputElement)) {
    return el;
  }
  let node: HTMLElement | null = el.parentElement;
  for (let depth = 0; node && depth < 5; depth += 1) {
    if (/control/i.test(node.className) || node.getAttribute('role') === 'combobox') {
      return node;
    }
    node = node.parentElement;
  }
  return el.parentElement?.parentElement ?? el;
}

function shown(el: Element): boolean {
  const rect = el.getBoundingClientRect();
  return rect.width > 0 && rect.height > 0;
}

function listedOptions(el: HTMLElement, before: Set<Element>): HTMLElement[] {
  const ids = `${el.getAttribute('aria-controls') ?? ''} ${el.getAttribute('aria-owns') ?? ''}`
    .split(/\s+/)
    .filter(Boolean);
  for (const id of ids) {
    const box = document.getElementById(id);
    const found = box ? Array.from(box.querySelectorAll<HTMLElement>('[role="option"]')).filter(shown) : [];
    if (found.length) {
      return found;
    }
  }
  return Array.from(document.querySelectorAll<HTMLElement>('[role="option"]')).filter(
    (option) => !before.has(option) && shown(option),
  );
}

async function waitForOptions(el: HTMLElement, before: Set<Element>, timeout: number): Promise<HTMLElement[]> {
  const end = Date.now() + timeout;
  while (Date.now() < end) {
    if (listedOptions(el, before).length) {
      await sleep(60); // let the list finish rendering
      return listedOptions(el, before);
    }
    await sleep(40);
  }
  return [];
}

function key(target: HTMLElement, name: string, code: number): void {
  target.dispatchEvent(
    new KeyboardEvent('keydown', { key: name, code: name, keyCode: code, which: code, bubbles: true, cancelable: true }),
  );
}

async function openCombo(el: HTMLElement): Promise<HTMLElement[]> {
  const before = new Set(document.querySelectorAll('[role="option"]'));
  const input = comboInput(el);
  if (input) {
    input.focus();
    key(input, 'ArrowDown', 40);
  } else {
    el.click();
  }
  let options = await waitForOptions(el, before, 500);
  if (!options.length && input) {
    comboControl(el).dispatchEvent(new MouseEvent('mousedown', { bubbles: true, cancelable: true, button: 0 }));
    options = await waitForOptions(el, before, 500);
  }
  return options;
}

function closeCombo(el: HTMLElement): void {
  const target = comboInput(el) ?? el;
  key(target, 'Escape', 27);
  target.blur();
}

function comboDisplay(el: HTMLElement): string | null {
  const control = comboControl(el);
  const single = control.querySelector('[class*="singleValue" i], [class*="single-value" i]');
  if (single) {
    return cleanText(single.textContent);
  }
  const multi = Array.from(
    control.querySelectorAll('[class*="multiValue__label" i], [class*="multi-value__label" i]'),
  )
    .map((node) => cleanText(node.textContent))
    .filter(Boolean);
  if (multi.length) {
    return multi.join(', ');
  }
  const clone = control.cloneNode(true) as HTMLElement;
  clone
    .querySelectorAll(
      'input, textarea, select, svg, [role="listbox"], [role="option"], [class*="menu" i], [class*="placeholder" i], [aria-live], [class*="a11y" i], .sr-only',
    )
    .forEach((node) => node.remove());
  const text = cleanText(clone.textContent);
  if (text && !PLACEHOLDER_OPTION.test(text)) {
    return text;
  }
  const input = comboInput(el);
  return input ? cleanText(input.value) : null;
}

async function readComboOptions(el: HTMLElement): Promise<string[]> {
  const options = await openCombo(el);
  const texts = options.map((option) => cleanText(option.textContent) ?? '').filter(Boolean);
  closeCombo(el);
  await sleep(30);
  return Array.from(new Set(texts)).slice(0, MAX_OPTIONS);
}

function chooseOption(options: HTMLElement[], value: string): HTMLElement | null {
  const wanted = value.trim().toLowerCase();
  const texts = options.map((option) => (cleanText(option.textContent) ?? '').toLowerCase());
  const exact = texts.findIndex((text) => text === wanted);
  if (exact >= 0) {
    return options[exact] ?? null;
  }
  // "Pune" picks "Pune, Maharashtra, India" in a search list, nothing looser.
  const starts = texts.findIndex((text) => text.startsWith(`${wanted},`) || text.startsWith(`${wanted} (`));
  return starts >= 0 ? (options[starts] ?? null) : null;
}

async function fillCombo(el: HTMLElement, value: string): Promise<FieldFillResult['status']> {
  let options = await openCombo(el);
  let match = chooseOption(options, value);
  const input = comboInput(el);
  if (!match && input) {
    // Lists that search as you type: type the value, then pick from what comes back.
    setNativeValue(input, value);
    input.dispatchEvent(new Event('input', { bubbles: true, composed: true }));
    options = await waitForOptions(el, new Set(), 2000);
    match = chooseOption(options, value);
  }
  if (!match) {
    if (input) {
      setNativeValue(input, '');
      input.dispatchEvent(new Event('input', { bubbles: true, composed: true }));
    }
    closeCombo(el);
    return 'failed';
  }
  match.scrollIntoView({ block: 'nearest' });
  match.dispatchEvent(new MouseEvent('mouseover', { bubbles: true }));
  match.click();
  await sleep(100);
  (input ?? el).blur();
  const now = comboDisplay(el)?.toLowerCase() ?? '';
  return now.includes(value.trim().toLowerCase()) ? 'filled' : 'failed';
}

function fullValueOf(entry: Entry): string | null {
  if (entry.kind === 'single' && !(entry.el instanceof HTMLSelectElement)) {
    return entry.el.value.trim() || null;
  }
  return currentValueOf(entry);
}

function currentValueOf(entry: Entry): string | null {
  if (entry.kind === 'combo') {
    return comboDisplay(entry.el);
  }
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

async function scanFields(): Promise<ScanResult> {
  const scrollX = window.scrollX;
  const scrollY = window.scrollY;
  const focused = document.activeElement;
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

    const isCombo =
      isComboInput(el) ||
      (!(el instanceof HTMLInputElement) &&
        !(el instanceof HTMLTextAreaElement) &&
        !(el instanceof HTMLSelectElement) &&
        !el.querySelector('input, select, textarea'));

    if (isCombo) {
      const options = await readComboOptions(el);
      entry = { kind: 'combo', el, options };
      const input = comboInput(el);
      descriptor = {
        id,
        // With options it is a dropdown and the value must be one of them.
        tag: options.length ? 'select' : 'input',
        type: options.length ? null : 'text',
        name: el.getAttribute('name'),
        inputId: el.id || null,
        label: getLabel(el),
        placeholder: cleanText(el.getAttribute('placeholder')),
        ariaLabel: cleanText(el.getAttribute('aria-label')),
        autocomplete: null,
        required: el.getAttribute('aria-required') === 'true' || Boolean(input?.required),
        options,
        helpText: helpText(el),
        currentValue: currentValueOf(entry),
      };
    } else if (el instanceof HTMLInputElement && el.type === 'radio') {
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
      const keyEl = primaryOf(entry);
      const before = tracked.get(keyEl);
      tracked.set(keyEl, {
        entry,
        question: descriptor.label ?? descriptor.ariaLabel ?? descriptor.placeholder ?? '',
        filled: before?.filled ?? null,
        written: before?.written ?? false,
        asked: before?.asked ?? false,
        sent: before?.sent ?? null,
      });
    }
  }

  if (focused instanceof HTMLElement) {
    focused.focus({ preventScroll: true });
  }
  window.scrollTo(scrollX, scrollY);

  const heading = Array.from(document.querySelectorAll('h1')).find((h) => isVisible(h as HTMLElement));
  return {
    url: window.location.href,
    title: document.title,
    pageHeading: cleanText(heading?.textContent) ?? null,
    fields: descriptors,
    uploads: scanUploads(),
  };
}

/**
 * Upload inputs are usually hidden behind a styled "Attach" button or drop zone, so one
 * counts when it or a close parent is visible.
 */
function uploadVisibleArea(input: HTMLInputElement): HTMLElement | null {
  if (input.disabled) {
    return null;
  }
  if (isVisible(input)) {
    return input;
  }
  const label = Array.from(input.labels ?? []).find((item) => isVisible(item));
  if (label) {
    return label;
  }
  let parent = input.parentElement;
  for (let depth = 0; parent && depth < 3; depth += 1) {
    if (isVisible(parent)) {
      return parent;
    }
    parent = parent.parentElement;
  }
  return null;
}

/** The nearest text around an upload field, such as its section title. */
function uploadSurroundings(input: HTMLInputElement): string | null {
  let parent = input.parentElement;
  for (let depth = 0; parent && depth < 4; depth += 1) {
    const text = textWithoutControls(parent);
    if (text) {
      return text.slice(0, 200);
    }
    parent = parent.parentElement;
  }
  return null;
}

function scanUploads(): UploadField[] {
  uploadEntries = new Map();
  const uploads: UploadField[] = [];
  for (const input of Array.from(document.querySelectorAll<HTMLInputElement>('input[type="file"]'))) {
    if (uploads.length >= MAX_UPLOADS) {
      break;
    }
    if (!uploadVisibleArea(input)) {
      continue;
    }
    const id = `up-${uploads.length}`;
    const own = [
      getLabel(input),
      cleanText(input.getAttribute('aria-label')),
      input.name,
      input.id,
      input.getAttribute('data-automation-id'),
    ].filter((part): part is string => Boolean(part));
    const around = uploadSurroundings(input);
    uploadEntries.set(id, input);
    uploads.push({
      id,
      label: getLabel(input) ?? cleanText(input.getAttribute('aria-label')) ?? around?.slice(0, 80) ?? 'File upload',
      purpose: uploadPurpose(own, around),
      accept: input.getAttribute('accept'),
      hasFile: Boolean(input.files?.length),
    });
  }
  return uploads;
}

function attachOne(input: HTMLInputElement, file: AttachFile): AttachResult['status'] {
  try {
    const bytes = bytesFromBase64(file.base64);
    const blob = new File([bytes as BlobPart], file.filename, {
      type: file.contentType || 'application/octet-stream',
      lastModified: Date.now(),
    });
    const transfer = new DataTransfer();
    transfer.items.add(blob);
    input.files = transfer.files;
    // Sites (and React, and drop zone libraries) pick the file up from these events.
    input.dispatchEvent(new Event('input', { bubbles: true }));
    input.dispatchEvent(new Event('change', { bubbles: true }));
    return input.files?.length ? 'attached' : 'failed';
  } catch {
    return 'failed';
  }
}

function attachFiles(files: AttachFile[], needs: string[]): AttachResult[] {
  const results: AttachResult[] = [];
  for (const file of files) {
    const input = uploadEntries.get(file.id);
    if (!input || !input.isConnected) {
      results.push({ id: file.id, status: 'failed', message: 'The upload field is no longer on the page.' });
      continue;
    }
    const status = attachOne(input, file);
    results.push({
      id: file.id,
      status,
      fileName: file.filename,
      message: status === 'failed' ? 'This site did not accept the file. Attach it yourself.' : undefined,
    });
  }
  for (const id of needs) {
    const input = uploadEntries.get(id);
    const area = input ? uploadVisibleArea(input) : null;
    if (area && area !== input) {
      area.style.outline = MARK_STYLES.needs;
      area.style.outlineOffset = '2px';
      input?.addEventListener(
        'change',
        () => {
          area.style.outline = '';
          area.style.outlineOffset = '';
        },
        { once: true },
      );
    } else if (input) {
      input.style.outline = MARK_STYLES.needs;
      input.style.outlineOffset = '2px';
    }
  }
  return results;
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

async function fillEntry(entry: Entry, value: string): Promise<FieldFillResult['status']> {
  if (entry.kind === 'combo') {
    return fillCombo(entry.el, value);
  }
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
  if (entry.kind === 'combo') {
    return [comboControl(entry.el)];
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
  return getLabel(entry.el) ?? cleanText(entry.el.getAttribute('aria-label') ?? entry.el.getAttribute('placeholder')) ?? id;
}

async function applyFills(
  fills: FillSuggestion[],
  needsYou: NeedsYou[],
  meta: { company: string | null; role: string | null },
): Promise<ApplyResult> {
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
    const lockedEl = entry.kind === 'radio' ? null : (entry.el as HTMLInputElement);
    if (lockedEl && (lockedEl.disabled || lockedEl.readOnly)) {
      results.push({ id: fill.id, status: 'unsupported', value: fill.value, message: 'Field is disabled or read-only.' });
      skipped += 1;
      continue;
    }

    const status = await fillEntry(entry, fill.value);
    if (status === 'filled') {
      filled += 1;
      const style = styleFor(fill);
      if (style) {
        mark(entry, style);
      }
      const record = tracked.get(primaryOf(entry));
      if (record) {
        record.filled = fullValueOf(entry);
        record.written = fill.kind === 'written';
        record.question = questionOf(fill.id);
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
      const record = tracked.get(primaryOf(entry));
      if (record) {
        record.asked = true;
      }
      mark(entry, MARK_STYLES.needs);
    }
  }
  return { results, filled, skipped };
}

function saveAnswers(form: HTMLFormElement | null): void {
  // Only the form being submitted: a header search box submitting must not save the application.
  const inScope = (el: HTMLElement) => el.isConnected && (form ? form.contains(el) : !el.closest('form'));
  const records = Array.from(tracked.values()).filter((record) => inScope(primaryOf(record.entry)));
  // Learn only from a form Auto Form worked on: a search box or newsletter form is not an application.
  const filledHere = records.some((record) => record.filled !== null);
  if (!filledHere && records.filter((record) => record.asked).length < 3) {
    return;
  }
  const answers: AnswersRequest['answers'] = [];
  for (const record of records) {
    const el = primaryOf(record.entry);
    if (!record.question || el.matches('input[type="search"], [role="searchbox"]')) {
      continue;
    }
    const answer = fullValueOf(record.entry);
    if (!answer || answer === record.sent) {
      continue;
    }
    if (record.written) {
      answers.push({ question: record.question, answer, edited: answer !== (record.filled ?? ''), source: 'written' });
    } else if (answer !== record.filled) {
      // The person answered this themselves, or corrected what was filled: learn it.
      // Long free text is kept as an example for writing, not reused word for word.
      const long = record.entry.kind === 'single' && (record.entry.el instanceof HTMLTextAreaElement || answer.length > 200);
      answers.push({
        question: record.question,
        answer,
        edited: record.filled !== null,
        source: long ? 'written' : 'typed',
      });
    } else {
      continue;
    }
    // Not cleared: if the page's validation stops this submit, the next one saves the final
    // text, and the server keeps one answer per page and question.
    record.sent = answer;
  }
  if (answers.length === 0) {
    return;
  }
  void browser.runtime
    .sendMessage({
      type: 'AUTO_FORM_SAVE_ANSWERS',
      payload: { url: window.location.href, company: lastMeta.company, role: lastMeta.role, answers: answers.slice(0, 60) },
    } satisfies RuntimeMessage)
    .catch(() => {
      // Saving answers is best effort; the form submits either way.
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
      (event) => saveAnswers(event.target instanceof HTMLFormElement ? event.target : null),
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
          saveAnswers(button.closest('form'));
        }
      },
      true,
    );

    browser.runtime.onMessage.addListener((message: RuntimeMessage, _sender, sendResponse) => {
      if (message?.type === 'AUTO_FORM_SCAN') {
        void scanFields().then(sendResponse);
        return true;
      }
      if (message?.type === 'AUTO_FORM_ATTACH') {
        sendResponse(attachFiles(message.files, message.needs));
        return false;
      }
      if (message?.type === 'AUTO_FORM_APPLY') {
        void applyFills(message.fills, message.needsYou ?? [], message.meta ?? { company: null, role: null }).then(
          sendResponse,
        );
        return true;
      }
      return false;
    });
  },
});
