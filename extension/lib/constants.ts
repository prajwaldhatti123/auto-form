export const DEFAULT_SERVER_URL = 'http://127.0.0.1:8000';
export const SERVER_URL_STORAGE_KEY = 'serverUrl';
export const CATEGORY_STORAGE_KEY = 'categoryId';
export const TOKEN_STORAGE_KEY = 'token';
export const WORKSPACE_STORAGE_KEY = 'workspaceId';

export const FILL_CONTEXT_STORAGE_KEY = 'fillContext';
export const LAST_RESULT_STORAGE_KEY = 'lastFillResult';
/** The AI can take a while on long forms; the app gives up on it at 90 seconds. */
export const FILL_TIMEOUT_MS = 120_000;
