import { ProblemDetail } from './types';

const API_BASE = import.meta.env.VITE_API_URL || 'http://localhost:8000';

let inMemoryToken: string | null = null;
let inMemoryRefreshToken: string | null = null;

export function setAccessToken(token: string | null): void {
  inMemoryToken = token;
}

export function getAccessToken(): string | null {
  return inMemoryToken;
}

export function setRefreshToken(token: string | null): void {
  inMemoryRefreshToken = token;
}

export function getRefreshToken(): string | null {
  return inMemoryRefreshToken;
}

export function clearTokens(): void {
  inMemoryToken = null;
  inMemoryRefreshToken = null;
}

export class ApiError extends Error {
  status: number;
  title: string;
  detail: string;
  type: string;
  extensions?: Record<string, unknown>;

  constructor(problem: ProblemDetail) {
    super(problem.detail || problem.title || 'API Error');
    this.name = 'ApiError';
    this.status = problem.status;
    this.title = problem.title;
    this.detail = problem.detail;
    this.type = problem.type;
    this.extensions = problem.extensions;
  }
}

export async function apiFetch<T>(
  endpoint: string,
  options: RequestInit = {}
): Promise<T> {
  const url = `${API_BASE}${endpoint.startsWith('/') ? endpoint : `/${endpoint}`}`;
  const headers = new Headers(options.headers || {});

  if (!headers.has('Content-Type') && !(options.body instanceof FormData)) {
    headers.set('Content-Type', 'application/json');
  }

  if (inMemoryToken && !headers.has('Authorization')) {
    headers.set('Authorization', `Bearer ${inMemoryToken}`);
  }

  // Generate RFC 9457 Request-Id for distributed tracing
  if (!headers.has('X-Request-Id')) {
    headers.set('X-Request-Id', crypto.randomUUID());
  }

  const response = await fetch(url, {
    ...options,
    headers,
  });

  if (response.status === 204) {
    return {} as T;
  }

  if (!response.ok) {
    let problem: ProblemDetail;
    try {
      problem = await response.json();
    } catch {
      problem = {
        type: 'about:blank',
        title: response.statusText,
        status: response.status,
        detail: `Request failed with status ${response.status}`,
      };
    }
    throw new ApiError(problem);
  }

  return response.json() as Promise<T>;
}
