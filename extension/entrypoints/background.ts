import { browser } from 'wxt/browser';

import { apiFetch, errorDetail, getConnection } from '../lib/api';
import { FILL_TIMEOUT_MS, LAST_RESULT_STORAGE_KEY } from '../lib/constants';
import type {
  AnswersRequest,
  ApplyResult,
  FillRequest,
  FillResponse,
  LastResult,
  RuntimeMessage,
  ScanAndFillResult,
  ScanResult,
} from '../lib/contracts';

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

async function scanAndFill(categoryId?: string | null, context = ''): Promise<ScanAndFillResult> {
  // The tab is fixed when the fill starts: switching tabs during a long AI wait must not
  // file the result under the other page.
  activeFill?.abort();
  const controller = new AbortController();
  activeFill = controller; // before any await, so Cancel always finds it
  const [tab] = await browser.tabs.query({ active: true, currentWindow: true });
  const url = tab?.url ?? '';
  await saveLastResult(url, null);
  try {
    const result = await runFill(tab, categoryId, context, controller);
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

  return { ok: true, scan, response: fillResponse, apply };
}

export default defineBackground(() => {
  browser.runtime.onMessage.addListener((message: RuntimeMessage, _sender, sendResponse) => {
    if (message?.type === 'AUTO_FORM_SCAN_AND_FILL') {
      scanAndFill(message.categoryId, message.context ?? '')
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
