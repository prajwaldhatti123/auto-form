import { useEffect, useState, type FormEvent } from 'react';
import { browser } from 'wxt/browser';

import { apiFetch, errorDetail, getConnection, type Connection } from '../../lib/api';
import {
  CATEGORY_STORAGE_KEY,
  DEFAULT_SERVER_URL,
  FILL_CONTEXT_STORAGE_KEY,
  LAST_RESULT_STORAGE_KEY,
  SERVER_URL_STORAGE_KEY,
  TOKEN_STORAGE_KEY,
  WORKSPACE_STORAGE_KEY,
} from '../../lib/constants';
import type {
  Account,
  CategorySummary,
  FieldFillResult,
  FillSuggestion,
  LastResult,
  RuntimeMessage,
  ScanAndFillResult,
  TokenResponse,
} from '../../lib/contracts';

type Status = 'idle' | 'working' | 'done' | 'error';

const CONTEXT_LIMIT = 20_000;

const AI_STATUS_TEXT: Record<string, string> = {
  ok: 'AI filled what plain matching could not.',
  partial: 'AI filled some fields; some answers could not be written in time.',
  unavailable: 'AI was not available, so only plain matches were filled.',
  off: 'AI is off. Add a Sarvam key in the app to fill harder questions.',
};

/** What the popup shows for one field: a short tag and its style. */
function fieldTag(
  fill: FillSuggestion | undefined,
  applied: FieldFillResult | undefined,
  needsYou: string | undefined,
  hadValue: boolean,
): { text: string; tone: string } {
  if (applied?.status === 'skipped_has_value' || (hadValue && !fill)) {
    return { text: 'kept yours', tone: 'muted' };
  }
  if (needsYou) {
    return { text: 'needs you', tone: 'needs' };
  }
  if (applied && applied.status !== 'filled') {
    return { text: applied.status.replace('_', ' '), tone: 'failed' };
  }
  if (!fill) {
    return { text: 'unmatched', tone: 'muted' };
  }
  if (fill.needsReview) {
    return { text: 'check this', tone: 'review' };
  }
  if (fill.kind === 'written') {
    return { text: 'written', tone: 'written' };
  }
  if (fill.kind && fill.kind !== 'matched') {
    return { text: 'ai', tone: 'ai' };
  }
  return { text: 'filled', tone: 'filled' };
}

function App() {
  const [connection, setConnection] = useState<Connection | null>(null);
  const [account, setAccount] = useState<Account | null>(null);
  const [serverUrl, setServerUrl] = useState(DEFAULT_SERVER_URL);
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [loggingIn, setLoggingIn] = useState(false);
  const [loginError, setLoginError] = useState<string | null>(null);
  const [categoryId, setCategoryId] = useState('');
  const [categories, setCategories] = useState<CategorySummary[]>([]);
  const [categoriesLoading, setCategoriesLoading] = useState(true);
  const [categoriesError, setCategoriesError] = useState<string | null>(null);
  const [status, setStatus] = useState<Status>('idle');
  const [result, setResult] = useState<ScanAndFillResult | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [context, setContext] = useState('');
  const [restoredAt, setRestoredAt] = useState<number | null>(null);
  const [tabUrl, setTabUrl] = useState<string | null>(null);

  function showLast(last: LastResult) {
    if (last.running || !last.result) {
      setStatus('working');
      setResult(null);
      return;
    }
    setResult(last.result);
    setStatus(last.result.ok ? 'done' : 'error');
    setRestoredAt(last.at);
  }

  // A popup reopened while a fill runs follows it to the end.
  useEffect(() => {
    if (!tabUrl) {
      return;
    }
    const listener = (changes: Record<string, { newValue?: unknown }>) => {
      const last = changes[LAST_RESULT_STORAGE_KEY]?.newValue as LastResult | undefined;
      if (last && last.url === tabUrl && last.result && status === 'working') {
        setResult(last.result);
        setStatus(last.result.ok ? 'done' : 'error');
      }
    };
    browser.storage.session.onChanged.addListener(listener);
    return () => browser.storage.session.onChanged.removeListener(listener);
  }, [tabUrl, status]);

  const savedUrl = connection?.serverUrl ?? DEFAULT_SERVER_URL;
  const token = connection?.token ?? null;
  const workspaceId = connection?.workspaceId ?? null;

  useEffect(() => {
    void browser.storage.local.get([CATEGORY_STORAGE_KEY, FILL_CONTEXT_STORAGE_KEY]).then((stored) => {
      const category: unknown = stored[CATEGORY_STORAGE_KEY];
      if (typeof category === 'string') {
        setCategoryId(category);
      }
      const savedContext: unknown = stored[FILL_CONTEXT_STORAGE_KEY];
      if (typeof savedContext === 'string') {
        setContext(savedContext);
      }
    });
    // Reopening the popup on the same page shows the last fill again.
    void Promise.all([
      browser.runtime.sendMessage({ type: 'AUTO_FORM_LAST_RESULT' }) as Promise<LastResult | null>,
      browser.tabs.query({ active: true, currentWindow: true }),
    ])
      .then(([last, [tab]]) => {
        if (tab?.url) {
          setTabUrl(tab.url);
        }
        if (last && tab?.url && last.url === tab.url) {
          showLast(last);
        }
      })
      .catch(() => {
        // Nothing to restore.
      });
    void getConnection().then((stored) => {
      setServerUrl(stored.serverUrl);
      setConnection(stored);
    });
  }, []);

  // Confirm the saved login still works, and find out which workspaces it can use.
  useEffect(() => {
    if (!connection?.token || account) {
      return;
    }
    let cancelled = false;
    apiFetch(connection, '/api/v1/auth/me')
      .then(async (response) => {
        if (cancelled) {
          return;
        }
        if (response.status === 401) {
          await saveConnection({ ...connection, token: null, workspaceId: null });
          setLoginError('Your login has expired. Log in again.');
        } else if (response.ok) {
          await adoptAccount(connection, (await response.json()) as Account);
        } else {
          setLoginError(await errorDetail(response));
        }
      })
      .catch(() => {
        if (!cancelled) {
          setLoginError(`Could not reach the Auto Form app at ${connection.serverUrl}.`);
        }
      });
    return () => {
      cancelled = true;
    };
  }, [connection, account]);

  useEffect(() => {
    if (!connection || !account || !workspaceId) {
      return;
    }
    let cancelled = false;
    setCategoriesLoading(true);
    setCategoriesError(null);

    apiFetch(connection, '/api/v1/categories')
      .then(async (response) => {
        if (!response.ok) {
          throw new Error(`HTTP ${response.status}`);
        }
        return (await response.json()) as { items: CategorySummary[] };
      })
      .then((data) => {
        if (cancelled) {
          return;
        }

        setCategories(data.items);
        setCategoryId((current) => {
          if (current && !data.items.some((category) => category.id === current)) {
            void browser.storage.local.set({ [CATEGORY_STORAGE_KEY]: '' });
            return '';
          }
          return current;
        });
      })
      .catch(() => {
        if (!cancelled) {
          setCategories([]);
          setCategoriesError('Could not load categories from the app.');
        }
      })
      .finally(() => {
        if (!cancelled) {
          setCategoriesLoading(false);
        }
      });

    return () => {
      cancelled = true;
    };
  }, [connection, account, workspaceId]);

  async function saveConnection(next: Connection) {
    await browser.storage.local.set({
      [SERVER_URL_STORAGE_KEY]: next.serverUrl,
      [TOKEN_STORAGE_KEY]: next.token ?? '',
      [WORKSPACE_STORAGE_KEY]: next.workspaceId ?? '',
    });
    setConnection(next);
  }

  /** Keeps the current workspace if still allowed, and picks the only one automatically. */
  async function adoptAccount(current: Connection, next: Account) {
    const { workspaces } = next;
    const kept = workspaces.find((workspace) => workspace.id === current.workspaceId);
    const only = workspaces.length === 1 ? workspaces[0] : undefined;
    await saveConnection({ ...current, workspaceId: (kept ?? only)?.id ?? null });
    setAccount(next);
  }

  async function login(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const url = (serverUrl.trim() || DEFAULT_SERVER_URL).replace(/\/+$/, '');
    // Saving the address first means a login token is only ever sent where it came from.
    const next: Connection = { serverUrl: url, token: null, workspaceId: null };
    setLoggingIn(true);
    setLoginError(null);

    try {
      const response = await apiFetch(next, '/api/v1/auth/token', {
        username: username.trim(),
        password,
      });
      if (!response.ok) {
        setLoginError(await errorDetail(response));
        return;
      }
      const body = (await response.json()) as TokenResponse;
      setPassword('');
      setShowPassword(false);
      await adoptAccount({ ...next, token: body.token }, body.account);
    } catch {
      setLoginError(`Could not reach the Auto Form app at ${url}. Is it running?`);
    } finally {
      setLoggingIn(false);
    }
  }

  async function logout() {
    if (!connection) {
      return;
    }
    try {
      await apiFetch(connection, '/api/v1/auth/logout', {});
    } catch {
      // The app may be stopped; forgetting the token here still logs this browser out.
    }
    await saveConnection({ ...connection, token: null, workspaceId: null });
    setAccount(null);
    setResult(null);
    setStatus('idle');
  }

  async function chooseWorkspace(id: string) {
    if (connection) {
      setResult(null);
      setStatus('idle');
      await saveConnection({ ...connection, workspaceId: id || null });
    }
  }

  async function chooseCategory(value: string) {
    setCategoryId(value);
    await browser.storage.local.set({ [CATEGORY_STORAGE_KEY]: value });
  }

  function changeContext(value: string) {
    const next = value.slice(0, CONTEXT_LIMIT);
    setContext(next);
    void browser.storage.local.set({ [FILL_CONTEXT_STORAGE_KEY]: next });
  }

  async function scanAndFill() {
    setStatus('working');
    setResult(null);
    setNotice(null);
    setRestoredAt(null);

    try {
      const response = (await browser.runtime.sendMessage({
        type: 'AUTO_FORM_SCAN_AND_FILL',
        categoryId: categoryId || null,
        context,
      })) as ScanAndFillResult | undefined;

      if (!response) {
        setStatus('error');
        setNotice('The background worker did not respond. Try reloading the extension.');
        return;
      }

      setResult(response);
      setStatus(response.ok ? 'done' : 'error');
    } catch (error) {
      setStatus('error');
      setNotice(error instanceof Error ? error.message : 'Unexpected error.');
    }
  }

  const scan = result?.ok ? result.scan : null;
  const apply = result?.ok ? result.apply : null;
  const suggestedFills = result?.ok ? (result.response.fills ?? []) : [];
  const fillsById = new Map(suggestedFills.map((fill) => [fill.id, fill]));
  const needsYou = result?.ok ? (result.response.needsYou ?? []) : [];
  const needsById = new Map(needsYou.map((item) => [item.id, item.reason]));
  const aiStatus = result?.ok ? (result.response.aiStatus ?? 'off') : null;
  const aiMessage = result?.ok ? result.response.aiMessage : null;
  const company = result?.ok ? result.response.company : null;
  const role = result?.ok ? result.response.role : null;

  if (!connection || (token && !account && !loginError)) {
    return (
      <main className="popup">
        <h1>Auto Form</h1>
        <p className="hint">Loading…</p>
      </main>
    );
  }

  if (!account) {
    return (
      <main className="popup">
        <header className="header">
          <div>
            <h1>Auto Form</h1>
            <p className="subtitle">Log in with your Auto Form account.</p>
          </div>
        </header>
        <form className="card" onSubmit={(event) => void login(event)}>
          <label htmlFor="server-url">App URL</label>
          <input
            id="server-url"
            type="url"
            value={serverUrl}
            onChange={(event) => setServerUrl(event.target.value)}
            placeholder={DEFAULT_SERVER_URL}
            spellCheck={false}
          />
          <label htmlFor="username">Username</label>
          <input
            id="username"
            type="text"
            value={username}
            onChange={(event) => setUsername(event.target.value)}
            autoComplete="username"
            autoCapitalize="none"
            spellCheck={false}
            required
          />
          <label htmlFor="password">Password</label>
          <div className="password">
            <input
              id="password"
              type={showPassword ? 'text' : 'password'}
              value={password}
              onChange={(event) => setPassword(event.target.value)}
              autoComplete="current-password"
              autoCapitalize="none"
              spellCheck={false}
              required
            />
            <button
              type="button"
              onClick={() => setShowPassword((current) => !current)}
              aria-label={showPassword ? 'Hide password' : 'Show password'}
              title={showPassword ? 'Hide password' : 'Show password'}
            >
              <svg viewBox="0 0 24 24" aria-hidden="true">
                <path d="M2 12s3.5-7 10-7 10 7 10 7-3.5 7-10 7S2 12 2 12Z" />
                <circle cx="12" cy="12" r="3" />
                {showPassword && <path d="M4 4l16 16" />}
              </svg>
            </button>
          </div>
          <button type="submit" className="primary" disabled={loggingIn}>
            {loggingIn ? 'Logging in…' : 'Log in'}
          </button>
          <p className="hint">
            No account yet?{' '}
            <a href={savedUrl} target="_blank" rel="noreferrer">
              Create one in the app
            </a>
          </p>
        </form>
        {loginError && <p className="error">{loginError}</p>}
      </main>
    );
  }

  return (
    <main className="popup">
      <header className="header">
        <div>
          <h1>Auto Form</h1>
          <p className="subtitle">Fill this page from your Auto Form app.</p>
        </div>
        <span className={`status-dot ${status}`} aria-hidden="true" />
      </header>

      <section className="card">
        <div className="account">
          <span>
            Logged in as <strong>{account.username}</strong>
          </span>
          <button type="button" className="secondary" onClick={() => void logout()}>
            Log out
          </button>
        </div>
        {(account.workspaces.length > 1 || !workspaceId) && (
          <>
            <label htmlFor="workspace">Workspace</label>
            <select
              id="workspace"
              value={workspaceId ?? ''}
              onChange={(event) => void chooseWorkspace(event.target.value)}
              disabled={status === 'working'}
            >
              <option value="">Choose a workspace</option>
              {account.workspaces.map((workspace) => (
                <option key={workspace.id} value={workspace.id}>
                  {workspace.name}
                </option>
              ))}
            </select>
          </>
        )}
        <p className="hint">
          <a href={savedUrl} target="_blank" rel="noreferrer">
            Open app
          </a>
        </p>
      </section>

      {workspaceId && (
        <>
      <section className="card">
        <label htmlFor="fill-category">Fill with category</label>
        <select
          id="fill-category"
          value={categoryId}
          onChange={(event) => void chooseCategory(event.target.value)}
          disabled={categoriesLoading || status === 'working'}
        >
          <option value="">Profile only (no category)</option>
          {categories.map((category) => (
            <option key={category.id} value={category.id}>
              {category.name} ({category.field_count})
            </option>
          ))}
        </select>
        {categoriesLoading ? (
          <p className="hint">Loading categories…</p>
        ) : categoriesError ? (
          <p className="hint">{categoriesError} Using profile fields only.</p>
        ) : categories.length === 0 ? (
          <p className="hint">No categories yet. Create one in your Auto Form app.</p>
        ) : (
          <p className="hint">Category fields match before common profile fields.</p>
        )}
      </section>

      <section className="card">
        <div className="label-row">
          <label htmlFor="fill-context">More context</label>
          {context && (
            <button
              type="button"
              className="link-button"
              onClick={() => changeContext('')}
              disabled={status === 'working'}
            >
              Clear
            </button>
          )}
        </div>
        <textarea
          id="fill-context"
          rows={4}
          value={context}
          onChange={(event) => changeContext(event.target.value)}
          placeholder="Paste the job description or anything about this application."
          aria-describedby="fill-context-help"
          disabled={status === 'working'}
        />
        <p id="fill-context-help" className="hint">
          Used to write answers like "Why join us?". Kept until you clear it.
          {context.length > CONTEXT_LIMIT * 0.9 && ` ${context.length}/${CONTEXT_LIMIT}`}
        </p>
      </section>

      <button
        type="button"
        className="primary"
        disabled={status === 'working'}
        aria-busy={status === 'working'}
        onClick={() => void scanAndFill()}
      >
        {status === 'working' ? 'Filling… this can take a minute' : 'Scan & fill this page'}
      </button>
      {status === 'working' && (
        <>
          <p className="hint" role="status">
            The AI is reading the form. Keep this tab open; you can close the popup and reopen it to see the result.
          </p>
          <button
            type="button"
            className="secondary"
            onClick={() => void browser.runtime.sendMessage({ type: 'AUTO_FORM_CANCEL_FILL' } satisfies RuntimeMessage)}
          >
            Cancel
          </button>
        </>
      )}
        </>
      )}

      {status === 'error' && !result && notice && <p className="error">{notice}</p>}
      {result && !result.ok && <p className="error">{result.error}</p>}

      {result?.ok && scan && apply && (
        <section className="results">
          <div className="summary">
            <span>
              <strong>{scan.fields.length}</strong> fields
            </span>
            <span>
              <strong>{apply.filled}</strong> filled
            </span>
            <span>
              <strong>{needsYou.length}</strong> need you
            </span>
          </div>

          {aiStatus && (
            <p className={`ai-status ${aiStatus}`} role="status">
              {aiMessage && aiStatus !== 'ok' ? `${AI_STATUS_TEXT[aiStatus]} ${aiMessage}` : AI_STATUS_TEXT[aiStatus]}
              {(company || role) && (
                <span className="ai-for">
                  {' '}
                  For {[role, company].filter(Boolean).join(' at ')}.
                </span>
              )}
            </p>
          )}
          {restoredAt && (
            <p className="hint">Last fill on this page, {new Date(restoredAt).toLocaleTimeString()}.</p>
          )}

          {scan.fields.length === 0 ? (
            <p className="empty">No supported fields found on this page.</p>
          ) : (
            <ul className="field-list">
              {scan.fields.map((field) => {
                const fillResult = apply.results.find((item) => item.id === field.id);
                const suggested = fillsById.get(field.id);
                const reason = needsById.get(field.id);
                const tag = fieldTag(suggested, fillResult, reason, Boolean(field.currentValue));
                const name = field.label ?? field.name ?? field.inputId ?? field.tag;

                return (
                  <li key={field.id}>
                    <div className="field-head">
                      <span className="field-label" title={name}>
                        {name}
                      </span>
                      <span className={`pill ${tag.tone}`}>{tag.text}</span>
                    </div>
                    {suggested && <span className="field-value" title={suggested.value}>{suggested.value}</span>}
                    {reason && <span className="field-reason">{reason}</span>}
                  </li>
                );
              })}
            </ul>
          )}

          {apply.skipped > 0 && (
            <p className="hint">{apply.skipped} suggestion(s) were not applied.</p>
          )}
          <div className="hint legend">
            <span>On the page:</span>
            <span className="legend-item">
              <span className="swatch ai" aria-hidden="true" /> AI
            </span>
            <span className="legend-item">
              <span className="swatch written" aria-hidden="true" /> written
            </span>
            <span className="legend-item">
              <span className="swatch review" aria-hidden="true" /> check
            </span>
            <span className="legend-item">
              <span className="swatch needs" aria-hidden="true" /> needs you
            </span>
          </div>
          {suggestedFills.some((fill) => fill.kind === 'written') && (
            <p className="hint">Read the written answers before you submit.</p>
          )}
        </section>
      )}
    </main>
  );
}

export default App;
