import type { components, paths } from "./schema";

/** `/health` 200 body, straight from the generated OpenAPI schema. */
export type Health = paths["/health"]["get"]["responses"][200]["content"]["application/json"];
export type User = components["schemas"]["UserOut"];
export type Credentials = { email: string; password: string };

const API_BASE = "/api";

export class ApiError extends Error {
  status: number;

  constructor(status: number, message: string) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }
}

/** The session is gone: refresh failed, so the app must return to /login. */
export class AuthExpiredError extends Error {
  constructor() {
    super("session expired");
    this.name = "AuthExpiredError";
  }
}

// The access token is deliberately module state, not localStorage: a reload
// recovers the session through the httpOnly refresh cookie instead.
let accessToken: string | null = null;
let authLostHandler: () => void = () => {};

export function setAccessToken(token: string | null): void {
  accessToken = token;
}

export function hasAccessToken(): boolean {
  return accessToken !== null;
}

export function onAuthLost(handler: () => void): void {
  authLostHandler = handler;
}

async function request(path: string, init: RequestInit = {}): Promise<Response> {
  const headers = new Headers(init.headers);
  headers.set("accept", "application/json");
  if (init.body !== undefined) {
    headers.set("content-type", "application/json");
  }
  if (accessToken !== null) {
    headers.set("authorization", `Bearer ${accessToken}`);
  }
  return fetch(`${API_BASE}${path}`, {
    ...init,
    headers,
    // The refresh cookie is httpOnly and scoped to /api/auth; it only travels
    // when the browser is told to include credentials.
    credentials: "include",
  });
}

async function readError(response: Response): Promise<ApiError> {
  let detail = `request failed with ${response.status}`;
  try {
    const body = (await response.json()) as { detail?: unknown };
    if (typeof body.detail === "string") {
      detail = body.detail;
    }
  } catch {
    // A non-JSON error body is not worth failing over; the status is enough.
  }
  return new ApiError(response.status, detail);
}

async function readJson<T>(response: Response): Promise<T> {
  if (!response.ok) {
    throw await readError(response);
  }
  // 204 No Content is a success with no body (logout), not a parse failure.
  if (response.status === 204) {
    return null as T;
  }
  return (await response.json()) as T;
}

let refreshInFlight: Promise<boolean> | null = null;

/**
 * Rotate the session using the httpOnly cookie. Concurrent callers share one
 * request: rotating twice would look like token reuse and revoke the family.
 */
export function refreshSession(): Promise<boolean> {
  refreshInFlight ??= (async () => {
    try {
      const response = await fetch(`${API_BASE}/auth/refresh`, {
        method: "POST",
        credentials: "include",
        headers: { accept: "application/json" },
      });
      if (!response.ok) {
        accessToken = null;
        return false;
      }
      const body = (await response.json()) as { access_token: string };
      accessToken = body.access_token;
      return true;
    } catch {
      accessToken = null;
      return false;
    } finally {
      refreshInFlight = null;
    }
  })();
  return refreshInFlight;
}

/**
 * Authenticated fetch: one silent refresh-and-retry on 401, never a loop, and a
 * failed refresh ends the session locally so the guard can redirect.
 */
export async function apiFetch<T>(path: string, init: RequestInit = {}): Promise<T> {
  let response = await request(path, init);

  if (response.status === 401 && accessToken !== null) {
    const refreshed = await refreshSession();
    if (!refreshed) {
      authLostHandler();
      throw new AuthExpiredError();
    }
    response = await request(path, init);
    if (response.status === 401) {
      accessToken = null;
      authLostHandler();
      throw new AuthExpiredError();
    }
  }

  return readJson<T>(response);
}

export function parseHealth(payload: unknown): Health {
  if (typeof payload !== "object" || payload === null) {
    throw new Error("health payload is not an object");
  }
  const { status } = payload as Record<string, unknown>;
  if (typeof status !== "string" || status.length === 0) {
    throw new Error("health payload has no status");
  }
  return { status };
}

export async function fetchHealth(signal?: AbortSignal): Promise<Health> {
  const response = await request("/health", { signal });
  if (!response.ok) {
    throw await readError(response);
  }
  return parseHealth(await response.json());
}

/**
 * `/health` carries no version, so the version comes from the OpenAPI document
 * the API already serves at `/api/openapi.json`.
 */
export function parseVersion(payload: unknown): string {
  if (typeof payload !== "object" || payload === null) {
    throw new Error("openapi document is not an object");
  }
  const info = (payload as Record<string, unknown>).info;
  if (typeof info !== "object" || info === null) {
    throw new Error("openapi document has no info");
  }
  const { version } = info as Record<string, unknown>;
  if (typeof version !== "string" || version.length === 0) {
    throw new Error("openapi document has no version");
  }
  return version;
}

export async function fetchApiVersion(signal?: AbortSignal): Promise<string> {
  const response = await fetch(`${API_BASE}/openapi.json`, { signal });
  if (!response.ok) {
    throw new ApiError(response.status, "openapi document unavailable");
  }
  return parseVersion(await response.json());
}

export async function login(credentials: Credentials): Promise<User> {
  const tokens = await apiFetch<{ access_token: string }>("/auth/login", {
    method: "POST",
    body: JSON.stringify(credentials),
  });
  setAccessToken(tokens.access_token);
  return currentUser();
}

export async function register(credentials: Credentials): Promise<User> {
  const tokens = await apiFetch<{ access_token: string }>("/auth/register", {
    method: "POST",
    body: JSON.stringify(credentials),
  });
  setAccessToken(tokens.access_token);
  return currentUser();
}

export function currentUser(): Promise<User> {
  return apiFetch<User>("/auth/me");
}

/**
 * Recover a session after a reload: the cookie is the only thing that survived,
 * so exchange it for an access token and then load the user.
 */
export async function restoreSession(): Promise<User | null> {
  if (!(await refreshSession())) {
    return null;
  }
  try {
    return await currentUser();
  } catch {
    setAccessToken(null);
    return null;
  }
}

export async function logout(): Promise<void> {
  try {
    await apiFetch<null>("/auth/logout", { method: "POST" });
  } finally {
    setAccessToken(null);
  }
}
