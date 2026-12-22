import { browser } from 'wxt/browser';

import {
  DEFAULT_SERVER_URL,
  SERVER_URL_STORAGE_KEY,
  TOKEN_STORAGE_KEY,
  WORKSPACE_STORAGE_KEY,
} from './constants';

export interface Connection {
  serverUrl: string;
  token: string | null;
  workspaceId: string | null;
}

export async function getConnection(): Promise<Connection> {
  const stored = await browser.storage.local.get([
    SERVER_URL_STORAGE_KEY,
    TOKEN_STORAGE_KEY,
    WORKSPACE_STORAGE_KEY,
  ]);
  const text = (key: string): string | null => {
    const value: unknown = stored[key];
    return typeof value === 'string' && value.trim() ? value.trim() : null;
  };

  return {
    serverUrl: (text(SERVER_URL_STORAGE_KEY) ?? DEFAULT_SERVER_URL).replace(/\/+$/, ''),
    token: text(TOKEN_STORAGE_KEY),
    workspaceId: text(WORKSPACE_STORAGE_KEY),
  };
}

/** Calls the app. Sends a POST when given a body, otherwise a GET. */
export function apiFetch(
  connection: Connection,
  path: string,
  body?: unknown,
  signal?: AbortSignal,
): Promise<Response> {
  const headers: Record<string, string> = {};
  if (connection.token) {
    headers.Authorization = `Bearer ${connection.token}`;
  }
  if (connection.workspaceId) {
    headers['X-Workspace-Id'] = connection.workspaceId;
  }
  if (body !== undefined) {
    headers['Content-Type'] = 'application/json';
  }

  return fetch(`${connection.serverUrl}${path}`, {
    method: body === undefined ? 'GET' : 'POST',
    headers,
    body: body === undefined ? undefined : JSON.stringify(body),
    // The token identifies the extension; the web app's login cookie must not be mixed in.
    credentials: 'omit',
    signal,
  });
}

export async function errorDetail(response: Response): Promise<string> {
  try {
    const body = (await response.json()) as { detail?: unknown };
    if (typeof body.detail === 'string') {
      return body.detail;
    }
  } catch {
    // Fall through to the generic message.
  }
  return `Auto Form app responded with HTTP ${response.status}.`;
}
