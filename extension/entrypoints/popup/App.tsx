import { useEffect, useState } from 'react';
import { browser } from 'wxt/browser';

import {
  CATEGORY_STORAGE_KEY,
  DEFAULT_SERVER_URL,
  SERVER_URL_STORAGE_KEY,
} from '../../lib/constants';
import type { CategorySummary, ScanAndFillResult } from '../../lib/contracts';

type Status = 'idle' | 'working' | 'done' | 'error';

function App() {
  const [serverUrl, setServerUrl] = useState(DEFAULT_SERVER_URL);
  const [savedUrl, setSavedUrl] = useState(DEFAULT_SERVER_URL);
  const [categoryId, setCategoryId] = useState('');
  const [categories, setCategories] = useState<CategorySummary[]>([]);
  const [categoriesLoading, setCategoriesLoading] = useState(true);
  const [categoriesError, setCategoriesError] = useState<string | null>(null);
  const [status, setStatus] = useState<Status>('idle');
  const [result, setResult] = useState<ScanAndFillResult | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  useEffect(() => {
    void browser.storage.local
      .get([SERVER_URL_STORAGE_KEY, CATEGORY_STORAGE_KEY])
      .then((stored) => {
        const value: unknown = stored[SERVER_URL_STORAGE_KEY];
        if (typeof value === 'string' && value.trim()) {
          setServerUrl(value);
          setSavedUrl(value);
        }

        const category: unknown = stored[CATEGORY_STORAGE_KEY];
        if (typeof category === 'string') {
          setCategoryId(category);
        }
      });
  }, []);

  useEffect(() => {
    let cancelled = false;
    setCategoriesLoading(true);
    setCategoriesError(null);

    fetch(`${savedUrl}/api/v1/categories`)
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
  }, [savedUrl]);

  async function saveServerUrl() {
    const normalized = (serverUrl.trim() || DEFAULT_SERVER_URL).replace(/\/+$/, '');
    await browser.storage.local.set({ [SERVER_URL_STORAGE_KEY]: normalized });
    setServerUrl(normalized);
    setSavedUrl(normalized);
    setNotice('App URL saved.');
  }

  async function chooseCategory(value: string) {
    setCategoryId(value);
    await browser.storage.local.set({ [CATEGORY_STORAGE_KEY]: value });
  }

  async function scanAndFill() {
    setStatus('working');
    setResult(null);
    setNotice(null);

    try {
      const response = (await browser.runtime.sendMessage({
        type: 'AUTO_FORM_SCAN_AND_FILL',
        categoryId: categoryId || null,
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
  const fillsById = new Map<string, string>();
  for (const fill of suggestedFills) {
    fillsById.set(fill.id, fill.value);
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
        <label htmlFor="server-url">App URL</label>
        <div className="row">
          <input
            id="server-url"
            type="url"
            value={serverUrl}
            onChange={(event) => setServerUrl(event.target.value)}
            placeholder={DEFAULT_SERVER_URL}
            spellCheck={false}
          />
          <button type="button" className="secondary" onClick={() => void saveServerUrl()}>
            Save
          </button>
        </div>
        <p className="hint">
          Using <code>{savedUrl}</code>{' '}
          <a href={savedUrl} target="_blank" rel="noreferrer">
            Open app
          </a>
        </p>
        {notice && <p className="notice">{notice}</p>}
      </section>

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

      <button
        type="button"
        className="primary"
        disabled={status === 'working'}
        onClick={() => void scanAndFill()}
      >
        {status === 'working' ? 'Scanning and filling...' : 'Scan & fill this page'}
      </button>

      {status === 'error' && !result && notice && <p className="error">{notice}</p>}
      {result && !result.ok && <p className="error">{result.error}</p>}

      {result?.ok && scan && apply && (
        <section className="results">
          <div className="summary">
            <span>
              <strong>{scan.fields.length}</strong> fields
            </span>
            <span>
              <strong>{suggestedFills.length}</strong> suggestions
            </span>
            <span>
              <strong>{apply.filled}</strong> filled
            </span>
          </div>

          {scan.fields.length === 0 ? (
            <p className="empty">No supported fields found on this page.</p>
          ) : (
            <ul className="field-list">
              {scan.fields.map((field) => {
                const fillResult = apply.results.find((item) => item.id === field.id);
                const suggested = fillsById.get(field.id);
                const name = field.label ?? field.name ?? field.inputId ?? field.tag;

                return (
                  <li key={field.id}>
                    <div className="field-head">
                      <span className="field-label">{name}</span>
                      <span className={`pill ${fillResult?.status ?? 'unmatched'}`}>
                        {fillResult?.status ?? 'unmatched'}
                      </span>
                    </div>
                    {suggested && <span className="field-value">{suggested}</span>}
                  </li>
                );
              })}
            </ul>
          )}

          {apply.skipped > 0 && (
            <p className="hint">{apply.skipped} suggestion(s) could not be applied.</p>
          )}
        </section>
      )}
    </main>
  );
}

export default App;
