import type { paths } from "./schema";

/** `/health` 200 body, straight from the generated OpenAPI schema. */
export type Health = paths["/health"]["get"]["responses"][200]["content"]["application/json"];

const API_BASE = "/api";

export class ApiError extends Error {
  status: number;

  constructor(status: number, message: string) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }
}

async function getJson(path: string, signal?: AbortSignal): Promise<unknown> {
  const response = await fetch(`${API_BASE}${path}`, {
    signal,
    headers: { accept: "application/json" },
  });
  if (!response.ok) {
    throw new ApiError(response.status, `GET ${path} failed with ${response.status}`);
  }
  return (await response.json()) as unknown;
}

/**
 * The API returns `{"status": "ok"}` on 200 and 503 when Postgres is down, so a
 * non-ok status arrives as a rejection, never as a body we have to interpret.
 */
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
  return parseHealth(await getJson("/health", signal));
}

/**
 * `/health` carries no version, and the backend is not ours to change here, so the
 * version comes from the OpenAPI document the API already serves at `/api/openapi.json`.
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
  return parseVersion(await getJson("/openapi.json", signal));
}
