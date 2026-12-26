export interface ApiError {
  status: number;
  errorKey: string;
  message: string;
}

export type ApiResult<T> = { ok: true; data: T } | { ok: false; error: ApiError };

const CSRF_HEADER = "X-CSRF-Token";
const SAFE_METHODS = ["GET", "HEAD", "OPTIONS"];

let csrfToken: string | null = null;
let onUnauthorized: (() => void) | null = null;

export const setCsrfToken = (token: string | null): void => {
  csrfToken = token;
};

export const setUnauthorizedHandler = (handler: (() => void) | null): void => {
  onUnauthorized = handler;
};

interface RequestOptions {
  method?: string;
  body?: unknown;
  file?: File;
}

export const apiClient = async <T>(path: string, options: RequestOptions = {}): Promise<ApiResult<T>> => {
  const method = (options.method ?? "GET").toUpperCase();
  const headers: Record<string, string> = { Accept: "application/json" };
  if (options.body !== undefined) headers["Content-Type"] = "application/json";
  if (options.file) headers["Content-Type"] = options.file.type || "application/octet-stream";
  if (!SAFE_METHODS.includes(method) && csrfToken) headers[CSRF_HEADER] = csrfToken;

  const response = await fetch(path, {
    method,
    headers,
    credentials: "include",
    body: options.file ?? (options.body === undefined ? undefined : JSON.stringify(options.body)),
  });

  if (response.status === 401) onUnauthorized?.();
  if (response.ok) {
    const data = response.status === 204 ? undefined : await response.json();
    return { ok: true, data: data as T };
  }

  const payload = (await response.json().catch(() => ({}))) as Partial<ApiError>;
  return {
    ok: false,
    error: { status: response.status, errorKey: payload.errorKey ?? "error.unknown", message: payload.message ?? "" },
  };
};

/** SWR fetcher: resolves with the data, throws the `ApiError` otherwise. */
export const apiFetcher = async <T>(path: string): Promise<T> => {
  const result = await apiClient<T>(path);
  if (!result.ok) throw result.error;
  return result.data;
};
