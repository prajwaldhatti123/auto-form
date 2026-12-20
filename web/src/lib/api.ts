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
};

export type CategoryFieldInput = {
  label: string;
  value: string;
  type: FieldType;
  source_id: string | null;
};

export type CategoryFieldUpdateInput = Partial<CategoryFieldInput>;

export type DataSource = {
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

export type ActivityEvent = {
  id: string;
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

export class ApiError extends Error {
  status: number;

  constructor(message: string, status: number) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(path, init);

  if (!response.ok) {
    let message = `Request failed (${response.status})`;
    try {
      const body = (await response.json()) as { detail?: unknown };
      if (typeof body.detail === 'string') {
        message = body.detail;
      }
    } catch {
      message = `Request failed (${response.status})`;
    }
    throw new ApiError(message, response.status);
  }

  if (response.status === 204) {
    return undefined as T;
  }

  return (await response.json()) as T;
}

const jsonHeaders = { 'Content-Type': 'application/json' };

export const api = {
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
  deleteDataSource: (id: string) =>
    request<void>(`/api/v1/data-sources/${encodeURIComponent(id)}`, { method: 'DELETE' }),
  activity: (limit = 100) =>
    request<{ items: ActivityEvent[]; total: number }>(`/api/v1/activity?limit=${limit}`),
  downloadUrl: (id: string) => `/api/v1/data-sources/${encodeURIComponent(id)}/download`,
};
