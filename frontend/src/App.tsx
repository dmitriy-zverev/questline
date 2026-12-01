import { useQuery } from "@tanstack/react-query";

import { fetchApiVersion, fetchHealth } from "./api/client";

const STATUS_STYLES = {
  live: "bg-emerald-400",
  unreachable: "bg-rose-400",
  checking: "bg-amber-400",
} as const;

export function App() {
  const health = useQuery({
    queryKey: ["health"],
    queryFn: ({ signal }) => fetchHealth(signal),
    refetchInterval: 10_000,
    retry: false,
  });
  const version = useQuery({
    queryKey: ["api-version"],
    queryFn: ({ signal }) => fetchApiVersion(signal),
    staleTime: Infinity,
  });

  const state = health.isPending ? "checking" : health.isSuccess ? "live" : "unreachable";

  return (
    <main className="mx-auto flex min-h-dvh w-full max-w-md flex-col justify-center gap-6 px-5 py-12">
      <header>
        <p className="text-xs font-medium uppercase tracking-[0.2em] text-neutral-500">life-rpg</p>
        <h1 className="mt-1 text-3xl font-semibold tracking-tight text-neutral-100">questline</h1>
      </header>

      <section className="rounded-xl border border-neutral-800 bg-neutral-900/60 p-5">
        <div className="flex items-center justify-between gap-3">
          <span className="text-sm text-neutral-400">API</span>
          <span
            role="status"
            aria-live="polite"
            className="flex items-center gap-2 text-sm font-medium text-neutral-200"
          >
            <span className={`size-2 rounded-full ${STATUS_STYLES[state]}`} aria-hidden="true" />
            {state}
          </span>
        </div>

        <dl className="mt-4 space-y-2 text-sm">
          <div className="flex items-center justify-between gap-3">
            <dt className="text-neutral-500">GET /api/health</dt>
            <dd className="font-mono text-neutral-300">
              {health.isSuccess ? "200 ok" : health.isError ? "failed" : "…"}
            </dd>
          </div>
          <div className="flex items-center justify-between gap-3">
            <dt className="text-neutral-500">version</dt>
            <dd className="font-mono text-neutral-300">
              {version.data ? `v${version.data}` : version.isError ? "unavailable" : "…"}
            </dd>
          </div>
        </dl>
      </section>

      {health.isError && (
        <div
          role="alert"
          className="flex items-center justify-between gap-3 rounded-lg border border-rose-900/60 bg-rose-950/40 px-4 py-3 text-sm text-rose-200"
        >
          <span>The API did not answer.</span>
          <button
            type="button"
            onClick={() => void health.refetch()}
            className="rounded-md border border-rose-800 px-3 py-1 font-medium text-rose-100 transition-colors hover:bg-rose-900/60"
          >
            retry
          </button>
        </div>
      )}

      <p className="text-xs text-neutral-600">
        This page exists to prove Caddy → /api → API → Postgres.
      </p>
    </main>
  );
}
