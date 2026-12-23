/** Rules for file upload fields: what a field wants, and whether a file fits it. */

export type UploadPurpose = 'resume' | 'cover_letter' | 'other';

const COVER_LETTER = /cover[\s_-]*letter|motivation[\s_-]*letter|coverletter/i;
const RESUME = /r[eé]sum[eé]|curriculum[\s_-]*vitae|(^|[^a-z])cv([^a-z]|$)/i;

function purposeIn(text: string): UploadPurpose | null {
  if (!text.trim()) {
    return null;
  }
  // "Cover letter" first: its section often sits next to the resume one.
  if (COVER_LETTER.test(text)) {
    return 'cover_letter';
  }
  if (RESUME.test(text)) {
    return 'resume';
  }
  return null;
}

/**
 * The field's own words (label, name, id) decide first; the text around it only when
 * those say nothing, since a section can mention both a resume and a cover letter.
 */
export function uploadPurpose(own: string[], around: string | null): UploadPurpose {
  return purposeIn(own.join(' ')) ?? purposeIn(around ?? '') ?? 'other';
}

function extensionOf(filename: string): string {
  const dot = filename.lastIndexOf('.');
  return dot >= 0 ? filename.slice(dot).toLowerCase() : '';
}

/** Whether a file matches an input's accept attribute ("" or missing accepts anything). */
export function acceptsFile(accept: string | null, filename: string, contentType: string | null): boolean {
  const rules = (accept ?? '')
    .split(',')
    .map((rule) => rule.trim().toLowerCase())
    .filter(Boolean);
  if (rules.length === 0) {
    return true;
  }
  const extension = extensionOf(filename);
  const type = (contentType ?? '').toLowerCase().split(';')[0]?.trim() ?? '';
  return rules.some((rule) => {
    if (rule.startsWith('.')) {
      return rule === extension;
    }
    if (rule.endsWith('/*')) {
      return Boolean(type) && type.startsWith(rule.slice(0, -1));
    }
    return rule === type;
  });
}

const TYPE_NAMES: Record<string, string> = {
  'application/pdf': 'PDF',
  'application/msword': 'DOC',
  'application/vnd.openxmlformats-officedocument.wordprocessingml.document': 'DOCX',
  'text/plain': 'TXT',
  'image/*': 'image',
};

/** "PDF or DOCX" from an accept attribute, for messages. */
export function acceptLabel(accept: string | null): string {
  const names: string[] = [];
  for (const rule of (accept ?? '').split(',')) {
    const trimmed = rule.trim().toLowerCase();
    if (!trimmed) {
      continue;
    }
    const name = trimmed.startsWith('.')
      ? trimmed.slice(1).toUpperCase()
      : (TYPE_NAMES[trimmed] ?? (trimmed.split('/')[1] ?? trimmed).toUpperCase());
    if (!names.includes(name)) {
      names.push(name);
    }
  }
  if (names.length <= 1) {
    return names[0] ?? 'other';
  }
  return `${names.slice(0, -1).join(', ')} or ${names[names.length - 1]}`;
}

export function base64FromBuffer(buffer: ArrayBuffer): string {
  const bytes = new Uint8Array(buffer);
  let binary = '';
  const chunk = 0x8000;
  for (let index = 0; index < bytes.length; index += chunk) {
    binary += String.fromCharCode(...bytes.subarray(index, index + chunk));
  }
  return btoa(binary);
}

export function bytesFromBase64(text: string): Uint8Array {
  const binary = atob(text);
  const bytes = new Uint8Array(binary.length);
  for (let index = 0; index < binary.length; index += 1) {
    bytes[index] = binary.charCodeAt(index);
  }
  return bytes;
}
