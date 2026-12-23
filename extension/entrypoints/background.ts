import { browser } from 'wxt/browser';

import { apiFetch, errorDetail, getConnection } from '../lib/api';
import { FILL_TIMEOUT_MS, LAST_RESULT_STORAGE_KEY } from '../lib/constants';
import type {
  AnswersRequest,
  ApplyResult,
  AttachFile,
  AttachResult,
  ChosenFile,
  ChosenFiles,
  FillRequest,
  FillResponse,
  LastResult,
  RuntimeMessage,
  ScanAndFillResult,
  ScanResult,
  UploadField,
} from '../lib/contracts';
import { acceptLabel, acceptsFile, base64FromBuffer } from '../lib/uploads';

const KEEPALIVE_MS = 20_000;

async function scanTab(tabId: number): Promise<ScanResult | null> {
  try {
    return (await browser.tabs.sendMessage(tabId, {
      type: 'AUTO_FORM_SCAN',
    } satisfies RuntimeMessage)) as ScanResult;
  } catch {
    // Tabs opened before the extension was installed or reloaded do not have the
    // content script yet, so inject it on demand and retry once.
  }

  try {
    await browser.scripting.executeScript({
      target: { tabId },
      files: ['/content-scripts/content.js'],
    });
    return (await browser.tabs.sendMessage(tabId, {
      type: 'AUTO_FORM_SCAN',
    } satisfies RuntimeMessage)) as ScanResult;
  } catch {
    return null;
  }
}

// The fill in progress, so the popup can cancel it.
let activeFill: AbortController | null = null;

async function saveLastResult(url: string, result: ScanAndFillResult | null): Promise<void> {
  const last: LastResult = result ? { url, at: Date.now(), result } : { url, at: Date.now(), running: true };
  try {
    await browser.storage.session.set({ [LAST_RESULT_STORAGE_KEY]: last });
  } catch {
    // Session storage is a convenience; the fill already happened.
  }
}

async function fetchFill(
  request: FillRequest,
  controller: AbortController,
): Promise<{ response: FillResponse } | { error: string }> {
  const connection = await getConnection();
  let timedOut = false;
  const timer = setTimeout(() => {
    timedOut = true;
    controller.abort();
  }, FILL_TIMEOUT_MS);
  // Chrome stops an idle service worker after about 30 seconds; an extension API
  // call now and then keeps it alive while the AI works.
  const keepalive = setInterval(() => {
    void browser.runtime.getPlatformInfo();
  }, KEEPALIVE_MS);
  try {
    const response = await apiFetch(connection, '/api/v1/fill', request, controller.signal);
    if (!response.ok) {
      return { error: await errorDetail(response) };
    }
    return { response: (await response.json()) as FillResponse };
  } catch {
    if (timedOut) {
      return { error: 'The app took longer than two minutes to answer. Try again, or fill fewer fields.' };
    }
    if (controller.signal.aborted) {
      return { error: 'Fill cancelled. Nothing was changed on the page.' };
    }
    return {
      error: `Could not reach the Auto Form app at ${connection.serverUrl}. Is it running and reachable?`,
    };
  } finally {
    clearTimeout(timer);
    clearInterval(keepalive);
  }
}

async function saveAnswers(payload: AnswersRequest): Promise<void> {
  const connection = await getConnection();
  if (!connection.token || !connection.workspaceId || (payload.answers ?? []).length === 0) {
    return;
  }
  try {
    await apiFetch(connection, '/api/v1/fill/answers', payload);
  } catch {
    // Past answers are best effort.
  }
}

const NO_FILES: ChosenFiles = { resume: null, coverLetter: null };

function needsMessage(upload: UploadField): string {
  if (upload.purpose === 'resume') {
    return 'No resume chosen. Pick one under "Files to attach" in this popup.';
  }
  if (upload.purpose === 'cover_letter') {
    return 'No cover letter chosen. Pick one under "Files to attach" in this popup.';
  }
  return 'Attach this file yourself.';
}

async function downloadFile(file: ChosenFile, signal: AbortSignal): Promise<string | null> {
  try {
    const connection = await getConnection();
    const response = await apiFetch(
      connection,
      `/api/v1/data-sources/${encodeURIComponent(file.id)}/download`,
      undefined,
      signal,
    );
    if (!response.ok) {
      return null;
    }
    return base64FromBuffer(await response.arrayBuffer());
  } catch {
    return null;
  }
}

/**
 * Attaches the chosen resume and cover letter to the upload fields that ask for them.
 * The file goes only to this page; the app's AI never sees it.
 */
async function attachUploads(
  tabId: number,
  uploads: UploadField[],
  files: ChosenFiles,
  signal: AbortSignal,
): Promise<AttachResult[]> {
  const results: AttachResult[] = [];
  const toAttach: { upload: UploadField; file: ChosenFile }[] = [];
  for (const upload of uploads) {
    if (upload.hasFile) {
      results.push({ id: upload.id, status: 'kept' });
      continue;
    }
    const file =
      upload.purpose === 'resume' ? files.resume : upload.purpose === 'cover_letter' ? files.coverLetter : null;
    if (!file) {
      results.push({ id: upload.id, status: 'needs', message: needsMessage(upload) });
      continue;
    }
    if (!acceptsFile(upload.accept, file.filename, file.contentType)) {
      results.push({
        id: upload.id,
        status: 'needs',
        fileName: file.filename,
        message: `This field takes ${acceptLabel(upload.accept)} files, and ${file.filename} is not one. Attach it yourself.`,
      });
      continue;
    }
    toAttach.push({ upload, file });
  }

  const downloaded = new Map<string, string | null>();
  const sending: AttachFile[] = [];
  for (const { upload, file } of toAttach) {
    if (!downloaded.has(file.id)) {
      downloaded.set(file.id, await downloadFile(file, signal));
    }
    const base64 = downloaded.get(file.id);
    if (!base64) {
      results.push({
        id: upload.id,
        status: 'failed',
        fileName: file.filename,
        message: `Could not get ${file.filename} from the app. Attach it yourself.`,
      });
      continue;
    }
    sending.push({ id: upload.id, filename: file.filename, contentType: file.contentType, base64 });
  }

  const needs = results.filter((item) => item.status !== 'kept').map((item) => item.id);
  if (signal.aborted || (sending.length === 0 && needs.length === 0)) {
    return results;
  }
  try {
    const attached = (await browser.tabs.sendMessage(tabId, {
      type: 'AUTO_FORM_ATTACH',
      files: sending,
      needs,
    } satisfies RuntimeMessage)) as AttachResult[];
    results.push(...attached);
  } catch {
    for (const file of sending) {
      results.push({ id: file.id, status: 'failed', fileName: file.filename, message: 'The page changed before the file could be attached.' });
    }
  }
  return results;
}

async function scanAndFill(
  categoryId?: string | null,
  context = '',
  files: ChosenFiles = NO_FILES,
): Promise<ScanAndFillResult> {
  // The tab is fixed when the fill starts: switching tabs during a long AI wait must not
  // file the result under the other page.
  activeFill?.abort();
  const controller = new AbortController();
  activeFill = controller; // before any await, so Cancel always finds it
  const [tab] = await browser.tabs.query({ active: true, currentWindow: true });
  const url = tab?.url ?? '';
  await saveLastResult(url, null);
  try {
    const result = await runFill(tab, categoryId, context, files, controller);
    await saveLastResult(url, result);
    return result;
  } finally {
    if (activeFill === controller) {
      activeFill = null;
    }
  }
}

async function runFill(
  tab: Browser.tabs.Tab | undefined,
  categoryId: string | null | undefined,
  context: string,
  files: ChosenFiles,
  controller: AbortController,
): Promise<ScanAndFillResult> {
  const connection = await getConnection();
  if (!connection.token || !connection.workspaceId) {
    return { ok: false, error: 'Log in and choose a workspace first.' };
  }

  if (!tab?.id) {
    return { ok: false, error: 'No active tab found.' };
  }

  if (!/^https?:\/\//i.test(tab.url ?? '')) {
    return {
      ok: false,
      error:
        'Chrome does not allow extensions to fill forms on browser pages, PDF viewers, or other restricted pages. Open the regular web page and try again.',
    };
  }

  const scan = await scanTab(tab.id);
  if (!scan) {
    return {
      ok: false,
      error:
        'Auto Form could not connect to this tab. Reload the page and try again. If the form is embedded inside another site, open the form directly in its own tab.',
    };
  }

  const request: FillRequest = {
    url: scan.url,
    title: scan.title,
    categoryId: categoryId || null,
    fields: scan.fields,
    context: context.trim(),
    pageHeading: scan.pageHeading,
  };

  const fetched = await fetchFill(request, controller);
  if ('error' in fetched) {
    return { ok: false, error: fetched.error };
  }
  if (controller.signal.aborted) {
    return { ok: false, error: 'Fill cancelled. Nothing was changed on the page.' };
  }
  const fillResponse = fetched.response;
  const fills = fillResponse.fills ?? [];

  let apply: ApplyResult;
  try {
    apply = (await browser.tabs.sendMessage(tab.id, {
      type: 'AUTO_FORM_APPLY',
      fills,
      needsYou: fillResponse.needsYou ?? [],
      meta: { company: fillResponse.company ?? null, role: fillResponse.role ?? null },
    } satisfies RuntimeMessage)) as ApplyResult;
  } catch {
    return {
      ok: false,
      error: 'The page changed before values could be applied. Reload and try again.',
    };
  }

  const attach = await attachUploads(tab.id, scan.uploads ?? [], files, controller.signal);
  return { ok: true, scan, response: fillResponse, apply, attach };
}

export default defineBackground(() => {
  browser.runtime.onMessage.addListener((message: RuntimeMessage, _sender, sendResponse) => {
    if (message?.type === 'AUTO_FORM_SCAN_AND_FILL') {
      scanAndFill(message.categoryId, message.context ?? '', message.files ?? NO_FILES)
        .then(sendResponse)
        .catch((error: unknown) => {
          sendResponse({
            ok: false,
            error: error instanceof Error ? error.message : 'Unexpected error.',
          } satisfies ScanAndFillResult);
        });
      return true;
    }

    if (message?.type === 'AUTO_FORM_CANCEL_FILL') {
      activeFill?.abort();
      sendResponse(true);
      return false;
    }

    if (message?.type === 'AUTO_FORM_LAST_RESULT') {
      browser.storage.session
        .get(LAST_RESULT_STORAGE_KEY)
        .then((stored) => sendResponse((stored[LAST_RESULT_STORAGE_KEY] as LastResult | undefined) ?? null))
        .catch(() => sendResponse(null));
      return true;
    }

    if (message?.type === 'AUTO_FORM_SAVE_ANSWERS') {
      void saveAnswers(message.payload);
      return false;
    }

    return false;
  });
});
