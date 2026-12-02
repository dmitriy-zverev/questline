import { useAuth } from "../auth/AuthProvider";
import { Card } from "../components/ui";
import { messages } from "../messages";

export function TodayScreen() {
  const { state } = useAuth();
  const user = state.status === "authenticated" ? state.user : null;

  return (
    <div className="flex flex-col gap-4">
      <Card>
        <p className="text-xs font-medium uppercase tracking-[0.2em] text-neutral-500">
          {messages.today.kicker}
        </p>
        <h2 className="mt-1 text-2xl font-semibold tracking-tight text-neutral-100">
          {messages.today.heading}
        </h2>
        <p className="mt-2 text-sm leading-relaxed text-neutral-400">{messages.today.body}</p>
      </Card>

      <Card>
        <dl className="grid gap-3 text-sm">
          <div className="flex items-baseline justify-between gap-4">
            <dt className="text-neutral-500">{messages.today.signedInAs}</dt>
            <dd className="truncate font-mono text-neutral-200">{user?.email ?? "…"}</dd>
          </div>
          <div className="flex items-baseline justify-between gap-4">
            <dt className="text-neutral-500">{messages.today.dailyTarget}</dt>
            <dd className="font-mono text-neutral-200">{messages.today.xp(user?.daily_target_xp ?? 0)}</dd>
          </div>
          <div className="flex items-baseline justify-between gap-4">
            <dt className="text-neutral-500">{messages.today.earnedToday}</dt>
            <dd className="font-mono text-neutral-500">{messages.today.xp(0)}</dd>
          </div>
        </dl>
      </Card>
    </div>
  );
}
