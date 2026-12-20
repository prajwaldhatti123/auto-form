import { browser } from 'wxt/browser';

import { DEFAULT_SERVER_URL, SERVER_URL_STORAGE_KEY } from '../lib/constants';
import type {
  ApplyResult,
  FillRequest,
  FillResponse,
  RuntimeMessage,
  ScanAndFillResult,
  ScanResult,
} from '../lib/contracts';

async function getServerUrl(): Promise<string> {
  const stored = await browser.storage.local.get(SERVER_URL_STORAGE_KEY);
  const value: unknown = stored[SERVER_URL_STORAGE_KEY];

  if (typeof value === 'string' && value.trim()) {
    return value.trim().replace(/\/+$/, '');
  }

  return DEFAULT_SERVER_URL;
}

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

  const serverUrl = await getServerUrl();
  const request: FillRequest = {
    url: scan.url,
    title: scan.title,
    categoryId: categoryId || null,
    fields: scan.fields,
  };

  let fillResponse: FillResponse;
  try {
    const response = await fetch(`${serverUrl}/api/v1/fill`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(request),
    });

    if (!response.ok) {
      let detail = `Auto Form app responded with HTTP ${response.status}.`;
      try {
        const body = (await response.json()) as { detail?: unknown };
        if (typeof body.detail === 'string') {
          detail = body.detail;
        }
      } catch {
        detail = `Auto Form app responded with HTTP ${response.status}.`;
      }
      return { ok: false, error: detail };
    }

    fillResponse = (await response.json()) as FillResponse;
  } catch {
    return {
      ok: false,
      error: `Could not reach the Auto Form app at ${serverUrl}. Is it running and reachable?`,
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
