import { useAuth } from "../auth/AuthProvider";
import { Card } from "../components/ui";

export function TodayScreen() {
  const { state } = useAuth();
  const user = state.status === "authenticated" ? state.user : null;

  return (
    <div className="flex flex-col gap-4">
      <Card>
        <p className="text-xs font-medium uppercase tracking-[0.2em] text-neutral-500">today</p>
        <h2 className="mt-1 text-2xl font-semibold tracking-tight text-neutral-100">
          Nothing is generated yet
        </h2>
        <p className="mt-2 text-sm leading-relaxed text-neutral-400">
          Quests arrive with the next slice: a weekly set generated once, then made visible here
          each morning at 04:00 Moscow time. Checking one off will earn XP and damage the weekly
          boss.
        </p>
      </Card>

      <Card>
        <dl className="grid gap-3 text-sm">
          <div className="flex items-baseline justify-between gap-4">
            <dt className="text-neutral-500">signed in as</dt>
            <dd className="truncate font-mono text-neutral-200">{user?.email ?? "…"}</dd>
          </div>
          <div className="flex items-baseline justify-between gap-4">
            <dt className="text-neutral-500">daily target</dt>
            <dd className="font-mono text-neutral-200">{user?.daily_target_xp ?? "…"} xp</dd>
          </div>
          <div className="flex items-baseline justify-between gap-4">
            <dt className="text-neutral-500">earned today</dt>
            <dd className="font-mono text-neutral-500">0 xp</dd>
          </div>
        </dl>
      </Card>
    </div>
  );
}
