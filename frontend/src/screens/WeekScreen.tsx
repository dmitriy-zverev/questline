import { Card } from "../components/ui";
import { copy } from "../copy";

export function WeekScreen() {
  return (
    <div className="flex flex-col gap-4">
      <Card>
        <p className="text-xs font-medium uppercase tracking-[0.2em] text-neutral-500">
          {copy.week.kicker}
        </p>
        <h2 className="mt-1 text-2xl font-semibold tracking-tight text-neutral-100">
          {copy.week.heading}
        </h2>
        <p className="mt-2 text-sm leading-relaxed text-neutral-400">{copy.week.body}</p>
      </Card>
    </div>
  );
}
