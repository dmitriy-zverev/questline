import { Card } from "../components/ui";
import { messages } from "../messages";

export function WeekScreen() {
  return (
    <div className="flex flex-col gap-4">
      <Card>
        <p className="text-xs font-medium uppercase tracking-[0.2em] text-neutral-500">
          {messages.week.kicker}
        </p>
        <h2 className="mt-1 text-2xl font-semibold tracking-tight text-neutral-100">
          {messages.week.heading}
        </h2>
        <p className="mt-2 text-sm leading-relaxed text-neutral-400">{messages.week.body}</p>
      </Card>
    </div>
  );
}
