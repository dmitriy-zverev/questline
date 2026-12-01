import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import {
  apiFetch,
  AuthExpiredError,
  hasAccessToken,
  parseHealth,
  parseVersion,
  refreshSession,
  setAccessToken,
} from "./client";

function json(status: number, body: unknown): Response {
  return new Response(JSON.stringify(body), {
    status,
    headers: { "content-type": "application/json" },
  });
}

const fetchMock = vi.fn<typeof fetch>();

beforeEach(() => {
  setAccessToken(null);
  fetchMock.mockReset();
  vi.stubGlobal("fetch", fetchMock);
});

afterEach(() => {
  vi.unstubAllGlobals();
});

describe("parseHealth", () => {
  it("accepts the documented body", () => {
    expect(parseHealth({ status: "ok" })).toEqual({ status: "ok" });
  });

  it("rejects a body without a status", () => {
    expect(() => parseHealth({})).toThrow(/no status/);
  });
});

describe("parseVersion", () => {
  it("reads info.version from the OpenAPI document", () => {
    expect(parseVersion({ info: { version: "0.1.0" } })).toBe("0.1.0");
  });

  it("rejects a document without a version", () => {
    expect(() => parseVersion({ info: {} })).toThrow(/no version/);
  });
});

describe("apiFetch", () => {
  it("returns the parsed body on success", async () => {
    fetchMock.mockResolvedValueOnce(json(200, { email: "a@b.co" }));

    await expect(apiFetch<{ email: string }>("/auth/me")).resolves.toEqual({ email: "a@b.co" });
    expect(fetchMock).toHaveBeenCalledTimes(1);
  });

  it("refreshes once on 401 and retries the original request", async () => {
    setAccessToken("stale");
    fetchMock
      .mockResolvedValueOnce(json(401, { detail: "expired" }))
      .mockResolvedValueOnce(json(200, { access_token: "fresh" }))
      .mockResolvedValueOnce(json(200, { email: "a@b.co" }));

    await expect(apiFetch("/auth/me")).resolves.toEqual({ email: "a@b.co" });

    const [first, second, third] = fetchMock.mock.calls.map((call) => String(call[0]));
    expect(first).toMatch(/\/auth\/me$/);
    expect(second).toMatch(/\/auth\/refresh$/);
    expect(third).toMatch(/\/auth\/me$/);
    expect(hasAccessToken()).toBe(true);
  });

  it("does not loop: a second 401 ends the session", async () => {
    setAccessToken("stale");
    fetchMock
      .mockResolvedValueOnce(json(401, { detail: "expired" }))
      .mockResolvedValueOnce(json(200, { access_token: "fresh" }))
      .mockResolvedValueOnce(json(401, { detail: "still expired" }));

    await expect(apiFetch("/auth/me")).rejects.toBeInstanceOf(AuthExpiredError);
    expect(fetchMock).toHaveBeenCalledTimes(3);
    expect(hasAccessToken()).toBe(false);
  });

  it("does not attempt a refresh when there was no token to begin with", async () => {
    fetchMock.mockResolvedValueOnce(json(401, { detail: "unauthorized" }));

    await expect(apiFetch("/auth/me")).rejects.toMatchObject({ status: 401 });
    expect(fetchMock).toHaveBeenCalledTimes(1);
  });

  it("shares one refresh between concurrent 401s, so the family is not replayed", async () => {
    setAccessToken("stale");
    fetchMock.mockImplementation(async (input) => {
      const url = String(input);
      if (url.endsWith("/auth/refresh")) {
        return json(200, { access_token: "fresh" });
      }
      return json(200, { ok: true });
    });
    fetchMock.mockResolvedValueOnce(json(401, { detail: "expired" }));
    fetchMock.mockResolvedValueOnce(json(401, { detail: "expired" }));

    await Promise.all([apiFetch("/auth/me"), apiFetch("/quests/today")]);

    const refreshes = fetchMock.mock.calls.filter((call) => String(call[0]).endsWith("/auth/refresh"));
    expect(refreshes).toHaveLength(1);
  });
});

describe("refreshSession", () => {
  it("reports failure and clears the token when the cookie is gone", async () => {
    setAccessToken("stale");
    fetchMock.mockResolvedValueOnce(json(401, { detail: "no cookie" }));

    await expect(refreshSession()).resolves.toBe(false);
    expect(hasAccessToken()).toBe(false);
  });
});
