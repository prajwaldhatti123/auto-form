import { browser } from 'wxt/browser';

import { apiFetch, errorDetail, getConnection } from '../lib/api';
import type {
  ApplyResult,
  FillRequest,
  FillResponse,
  RuntimeMessage,
  ScanAndFillResult,
  ScanResult,
} from '../lib/contracts';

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

async function scanAndFill(categoryId?: string | null): Promise<ScanAndFillResult> {
  const connection = await getConnection();
  if (!connection.token || !connection.workspaceId) {
    return { ok: false, error: 'Log in and choose a workspace first.' };
  }

  const [tab] = await browser.tabs.query({ active: true, currentWindow: true });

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
    context: '',
  };

  let fillResponse: FillResponse;
  try {
    const response = await apiFetch(connection, '/api/v1/fill', request);

    if (!response.ok) {
      return { ok: false, error: await errorDetail(response) };
    }

    fillResponse = (await response.json()) as FillResponse;
  } catch {
    return {
      ok: false,
      error: `Could not reach the Auto Form app at ${connection.serverUrl}. Is it running and reachable?`,
    };
  }

  const fills = fillResponse.fills ?? [];

  let apply: ApplyResult;
  try {
    apply = (await browser.tabs.sendMessage(tab.id, {
      type: 'AUTO_FORM_APPLY',
      fills,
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
      scanAndFill(message.categoryId)
        .then(sendResponse)
        .catch((error: unknown) => {
          sendResponse({
            ok: false,
            error: error instanceof Error ? error.message : 'Unexpected error.',
          } satisfies ScanAndFillResult);
        });
      return true;
    }

    return false;
  });
});
