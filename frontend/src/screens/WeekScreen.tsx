import { Card } from "../components/ui";

export function WeekScreen() {
  return (
    <div className="flex flex-col gap-4">
      <Card>
        <p className="text-xs font-medium uppercase tracking-[0.2em] text-neutral-500">week</p>
        <h2 className="mt-1 text-2xl font-semibold tracking-tight text-neutral-100">
          Unlocks with quests
        </h2>
        <p className="mt-2 text-sm leading-relaxed text-neutral-400">
          The boss bar, the streak and the XP curve all read the ledger. Until quests exist the
          ledger is empty, so this tab stays closed.
        </p>
      </Card>
    </div>
  );
}
