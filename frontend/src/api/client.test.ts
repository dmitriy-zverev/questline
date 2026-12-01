import { afterEach, describe, expect, it, vi } from "vitest";

import { ApiError, fetchApiVersion, fetchHealth, parseHealth, parseVersion } from "./client";

function respond(status: number, body: unknown): void {
  vi.stubGlobal(
    "fetch",
    vi.fn(async () => new Response(JSON.stringify(body), { status })),
  );
}

afterEach(() => {
  vi.unstubAllGlobals();
});

describe("parseHealth", () => {
  it("accepts the status object the API returns", () => {
    expect(parseHealth({ status: "ok" })).toEqual({ status: "ok" });
  });

  it("rejects a payload without a status", () => {
    expect(() => parseHealth({ detail: "database unavailable" })).toThrow(/status/);
  });

  it("rejects a non-object payload", () => {
    expect(() => parseHealth("ok")).toThrow(/object/);
  });
});

describe("fetchHealth", () => {
  it("calls /api/health on the same origin", async () => {
    respond(200, { status: "ok" });

    await expect(fetchHealth()).resolves.toEqual({ status: "ok" });
    expect(fetch).toHaveBeenCalledWith("/api/health", expect.objectContaining({}));
  });

  it("raises ApiError when the API reports an unhealthy database", async () => {
    respond(503, { detail: "database unavailable" });

    await expect(fetchHealth()).rejects.toBeInstanceOf(ApiError);
  });
});

describe("parseVersion", () => {
  it("reads info.version from the OpenAPI document", () => {
    expect(parseVersion({ info: { title: "questline", version: "0.1.0" } })).toBe("0.1.0");
  });

  it("rejects a document without info", () => {
    expect(() => parseVersion({ paths: {} })).toThrow(/info/);
  });
});

describe("fetchApiVersion", () => {
  it("reads the version the API serves", async () => {
    respond(200, { info: { title: "questline", version: "0.1.0" } });

    await expect(fetchApiVersion()).resolves.toBe("0.1.0");
  });
});
