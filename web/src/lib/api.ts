export type FieldType =
  | 'text'
  | 'email'
  | 'phone'
  | 'url'
  | 'long_text'
  | 'number'
  | 'date';

export type ProfileField = {
  key: string;
  label: string;
  category: string;
  value: string;
  type: FieldType;
  source_id: string | null;
  source_name: string | null;
  source_kind: string | null;
};

export type ProfileResponse = {
  fields: ProfileField[];
  updated_at: string | null;
};

export type CategoryField = {
  key: string;
  label: string;
  value: string;
  type: FieldType;
  source_id: string | null;
  source_name: string | null;
  source_kind: string | null;
};

export type CategorySummary = {
  id: string;
  name: string;
  description: string;
  field_count: number;
  created_at: string;
  updated_at: string;
};

export type CategoryDetail = CategorySummary & {
  fields: CategoryField[];
};

export type CategoryInput = {
  name: string;
  description: string;
  template_id?: string;
};

export type CategoryFieldInput = {
  label: string;
  value: string;
  type: FieldType;
  source_id: string | null;
};

export type CategoryFieldUpdateInput = Partial<CategoryFieldInput>;

export type DocumentJob = {
  step: 'read' | 'facts' | 'done';
  status: 'queued' | 'running' | 'ready' | 'failed' | 'waiting_for_key';
  error: string | null;
};

/** What a document is. Resumes and cover letters can be attached to job applications by the extension. */
export type DocumentKind = 'resume' | 'cover_letter' | 'document' | 'dataset' | 'note';

export type DataSource = {
  job?: DocumentJob | null;
  id: string;
  name: string;
  original_filename: string;
  extension: string;
  kind: string;
  content_type: string | null;
  size_bytes: number;
  status: string;
  char_count: number;
  created_at: string;
};

export type DataSourceDetail = DataSource & {
  preview_text: string;
  linked_fields: string[];
};

export type Workspace = {
  id: string;
  name: string;
  role: 'owner' | 'member';
  member_count: number;
};

export type Account = {
  id: string;
  username: string;
  workspaces: Workspace[];
};

export type WorkspaceMember = {
  user_id: string;
  username: string;
  role: 'owner' | 'member';
  joined_at: string;
};

export type WorkspaceDetail = {
  id: string;
  name: string;
  role: 'owner' | 'member';
  members: WorkspaceMember[];
};

export type CategoryTemplate = {
  id: string;
  group: string;
  name: string;
  description: string;
  fields: { label: string; type: FieldType; value: string }[];
};

export type JsonProblem = { path: string; message: string; line: number | null };

export type JsonChange = { kind: 'added' | 'updated' | 'removed'; label: string };

export type JsonEditResult = {
  valid: boolean;
  saved: boolean;
  errors: JsonProblem[];
  changes: JsonChange[];
  category_id: string | null;
};

export type ActivityEvent = {
  id: string;
  username: string | null;
  event_type: string;
  title: string;
  description: string;
  metadata: Record<string, unknown>;
  created_at: string;
};

export type OverviewStats = {
  data_sources: number;
  categories: number;
  profile_filled: number;
  profile_total: number;
  fill_requests: number;
  activity_events: number;
};

export type OverviewResponse = {
  stats: OverviewStats;
  recent_sources: DataSource[];
  recent_activity: ActivityEvent[];
};

export type BrainFact = {
  id: string;
  label: string;
  value: string;
  unit: string;
  period: 'year' | 'month' | 'none' | string;
  kind: 'fact' | 'story';
  sourceId: string | null;
  sourceName: string | null;
  page: number | null;
  confidence: number;
  status: 'suggested' | 'confirmed' | 'rejected';
  sensitive: boolean;
  edited: boolean;
  sourceDeleted: boolean;
};

export type FactInput = {
  label: string;
  value: string;
  unit?: string;
  period?: 'year' | 'month' | 'none';
  kind?: 'fact' | 'story';
  sensitive?: boolean | null;
};

export type FactUpdate = Partial<FactInput> & { status?: BrainFact['status'] };

export type StandingAnswer = { id: string; question: string; answer: string; updatedAt: string };

export type PastAnswer = {
  id: string;
  company: string | null;
  role: string | null;
  question: string;
  answer: string;
  editedByUser: boolean;
  url: string;
  createdAt: string;
  /** "typed": an answer you gave yourself; "written": the final text of an AI-written answer. */
  source: 'typed' | 'written';
};

export type AIStatus = {
  keySet: boolean;
  model: string;
  usageThisMonth: {
    requests: number;
    promptTokens: number;
    completionTokens: number;
    estimatedInr: number;
  };
};

export class ApiError extends Error {
  status: number;

  constructor(message: string, status: number) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
  }
}

/** Fired when the server says the login has ended, so the app can show the login page. */
export const LOGGED_OUT_EVENT = 'auto-form:logged-out';

let currentWorkspaceId: string | null = null;

/** Sets the workspace every following request works in. */
export function setApiWorkspace(id: string | null) {
  currentWorkspaceId = id;
}

function errorMessage(detail: unknown): string | null {
  if (typeof detail === 'string') {
    return detail;
  }
  if (Array.isArray(detail)) {
    const first = detail[0] as { msg?: unknown } | undefined;
    return typeof first?.msg === 'string' ? first.msg : null;
  }
  return null;
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const headers = new Headers(init?.headers);
  if (currentWorkspaceId) {
    headers.set('X-Workspace-Id', currentWorkspaceId);
  }
  const response = await fetch(path, { ...init, headers });

  if (!response.ok) {
    let message = `Request failed (${response.status})`;
    try {
      const body = (await response.json()) as { detail?: unknown };
      message = errorMessage(body.detail) ?? message;
    } catch {
      message = `Request failed (${response.status})`;
    }
    if (response.status === 401 && !path.startsWith('/api/v1/auth/')) {
      window.dispatchEvent(new Event(LOGGED_OUT_EVENT));
    }
    throw new ApiError(message, response.status);
  }

  if (response.status === 204) {
    return undefined as T;
  }

  return (await response.json()) as T;
}

const jsonHeaders = { 'Content-Type': 'application/json' };

function send<T>(method: string, path: string, body: unknown): Promise<T> {
  return request<T>(path, { method, headers: jsonHeaders, body: JSON.stringify(body) });
}

export const api = {
  me: () => request<Account>('/api/v1/auth/me'),
  signup: (username: string, password: string) =>
    send<Account>('POST', '/api/v1/auth/signup', { username, password }),
  login: (username: string, password: string) =>
    send<Account>('POST', '/api/v1/auth/login', { username, password }),
  logout: () => request<void>('/api/v1/auth/logout', { method: 'POST' }),
  workspace: () => request<WorkspaceDetail>('/api/v1/workspace'),
  renameWorkspace: (name: string) =>
    send<WorkspaceDetail>('PATCH', '/api/v1/workspace', { name }),
  addMember: (username: string) =>
    send<WorkspaceDetail>('POST', '/api/v1/workspace/members', { username }),
  removeMember: (userId: string) =>
    request<void>(`/api/v1/workspace/members/${encodeURIComponent(userId)}`, {
      method: 'DELETE',
    }),
  categoryTemplates: () =>
    request<{ items: CategoryTemplate[] }>('/api/v1/category-templates'),
  exampleCategoryJson: () => request<{ text: string }>('/api/v1/categories/example-json'),
  createCategoryFromJson: (text: string, dryRun: boolean) =>
    send<JsonEditResult>('POST', '/api/v1/categories/json', { text, dry_run: dryRun }),
  categoryJson: (id: string) =>
    request<{ text: string }>(`/api/v1/categories/${encodeURIComponent(id)}/json`),
  saveCategoryJson: (id: string, text: string, dryRun: boolean) =>
    send<JsonEditResult>('PUT', `/api/v1/categories/${encodeURIComponent(id)}/json`, {
      text,
      dry_run: dryRun,
    }),
  profileJson: () => request<{ text: string }>('/api/v1/profile/json'),
  saveProfileJson: (text: string, dryRun: boolean) =>
    send<JsonEditResult>('PUT', '/api/v1/profile/json', { text, dry_run: dryRun }),
  overview: () => request<OverviewResponse>('/api/v1/overview'),
  profile: () => request<ProfileResponse>('/api/v1/profile'),
  updateProfile: (values: Record<string, string>) =>
    request<ProfileResponse>('/api/v1/profile', {
      method: 'PUT',
      headers: jsonHeaders,
      body: JSON.stringify({ values }),
    }),
  categories: () => request<{ items: CategorySummary[]; total: number }>('/api/v1/categories'),
  category: (id: string) =>
    request<CategoryDetail>(`/api/v1/categories/${encodeURIComponent(id)}`),
  createCategory: (input: CategoryInput) =>
    request<CategoryDetail>('/api/v1/categories', {
      method: 'POST',
      headers: jsonHeaders,
      body: JSON.stringify(input),
    }),
  updateCategory: (id: string, input: Partial<CategoryInput>) =>
    request<CategoryDetail>(`/api/v1/categories/${encodeURIComponent(id)}`, {
      method: 'PATCH',
      headers: jsonHeaders,
      body: JSON.stringify(input),
    }),
  deleteCategory: (id: string) =>
    request<void>(`/api/v1/categories/${encodeURIComponent(id)}`, { method: 'DELETE' }),
  createCategoryField: (categoryId: string, input: CategoryFieldInput) =>
    request<CategoryDetail>(`/api/v1/categories/${encodeURIComponent(categoryId)}/fields`, {
      method: 'POST',
      headers: jsonHeaders,
      body: JSON.stringify(input),
    }),
  updateCategoryField: (categoryId: string, key: string, input: CategoryFieldUpdateInput) =>
    request<CategoryDetail>(
      `/api/v1/categories/${encodeURIComponent(categoryId)}/fields/${encodeURIComponent(key)}`,
      {
        method: 'PATCH',
        headers: jsonHeaders,
        body: JSON.stringify(input),
      },
    ),
  deleteCategoryField: (categoryId: string, key: string) =>
    request<CategoryDetail>(
      `/api/v1/categories/${encodeURIComponent(categoryId)}/fields/${encodeURIComponent(key)}`,
      { method: 'DELETE' },
    ),
  dataSources: () => request<{ items: DataSource[]; total: number }>('/api/v1/data-sources'),
  dataSource: (id: string) =>
    request<DataSourceDetail>(`/api/v1/data-sources/${encodeURIComponent(id)}`),
  uploadDataSource: (file: File, name?: string) => {
    const form = new FormData();
    form.append('file', file);
    if (name?.trim()) {
      form.append('name', name.trim());
    }
    return request<DataSourceDetail>('/api/v1/data-sources', { method: 'POST', body: form });
  },
  setDataSourceKind: (id: string, kind: DocumentKind) =>
    send<DataSourceDetail>('PATCH', `/api/v1/data-sources/${encodeURIComponent(id)}`, { kind }),
  deleteDataSource: (id: string) =>
    request<void>(`/api/v1/data-sources/${encodeURIComponent(id)}`, { method: 'DELETE' }),
  readAgain: (id: string) =>
    request<DataSourceDetail>(`/api/v1/data-sources/${encodeURIComponent(id)}/read-again`, {
      method: 'POST',
    }),
  facts: () => request<{ items: BrainFact[] }>('/api/v1/brain/facts'),
  createFact: (input: FactInput) => send<BrainFact>('POST', '/api/v1/brain/facts', input),
  updateFact: (id: string, input: FactUpdate) =>
    send<BrainFact>('PATCH', `/api/v1/brain/facts/${encodeURIComponent(id)}`, input),
  deleteFact: (id: string) =>
    request<void>(`/api/v1/brain/facts/${encodeURIComponent(id)}`, { method: 'DELETE' }),
  factsJson: () => request<{ text: string }>('/api/v1/brain/facts/json'),
  saveFactsJson: (text: string, dryRun: boolean) =>
    send<JsonEditResult>('PUT', '/api/v1/brain/facts/json', { text, dry_run: dryRun }),
  standingAnswers: () => request<{ items: StandingAnswer[] }>('/api/v1/brain/standing-answers'),
  createStandingAnswer: (question: string, answer: string) =>
    send<StandingAnswer>('POST', '/api/v1/brain/standing-answers', { question, answer }),
  updateStandingAnswer: (id: string, question: string, answer: string) =>
    send<StandingAnswer>('PUT', `/api/v1/brain/standing-answers/${encodeURIComponent(id)}`, {
      question,
      answer,
    }),
  deleteStandingAnswer: (id: string) =>
    request<void>(`/api/v1/brain/standing-answers/${encodeURIComponent(id)}`, { method: 'DELETE' }),
  standingAnswersJson: () => request<{ text: string }>('/api/v1/brain/standing-answers/json'),
  saveStandingAnswersJson: (text: string, dryRun: boolean) =>
    send<JsonEditResult>('PUT', '/api/v1/brain/standing-answers/json', { text, dry_run: dryRun }),
  pastAnswers: () => request<{ items: PastAnswer[] }>('/api/v1/brain/past-answers'),
  updatePastAnswer: (id: string, answer: string) =>
    send<PastAnswer>('PUT', `/api/v1/brain/past-answers/${encodeURIComponent(id)}`, { answer }),
  deletePastAnswer: (id: string) =>
    request<void>(`/api/v1/brain/past-answers/${encodeURIComponent(id)}`, { method: 'DELETE' }),
  pastAnswersJson: () => request<{ text: string }>('/api/v1/brain/past-answers/json'),
  savePastAnswersJson: (text: string, dryRun: boolean) =>
    send<JsonEditResult>('PUT', '/api/v1/brain/past-answers/json', { text, dry_run: dryRun }),
  writingNotes: () => request<{ notes: string }>('/api/v1/brain/writing-notes'),
  saveWritingNotes: (notes: string) =>
    send<{ notes: string }>('PUT', '/api/v1/brain/writing-notes', { notes }),
  aiStatus: () => request<AIStatus>('/api/v1/ai/status'),
  activity: (limit = 100) =>
    request<{ items: ActivityEvent[]; total: number }>(`/api/v1/activity?limit=${limit}`),
  // A plain link cannot send headers, so the workspace goes in the address.
  downloadUrl: (id: string) =>
    `/api/v1/data-sources/${encodeURIComponent(id)}/download?workspace_id=${encodeURIComponent(currentWorkspaceId ?? '')}`,
};
