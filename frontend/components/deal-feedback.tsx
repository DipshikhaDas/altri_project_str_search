import type { Feedback } from "@/lib/api";

const dateFormat = new Intl.DateTimeFormat("en-US", { month: "short", day: "numeric", year: "numeric", timeZone: "UTC" });

/** Group a client's feedback by deal, newest first (same order the backend uses to pick the latest). */
export function feedbackByDeal(feedback: Feedback[]): Record<string, Feedback[]> {
  const sorted = [...feedback].sort(
    (a, b) => b.created_at.localeCompare(a.created_at) || (b.id ?? 0) - (a.id ?? 0),
  );
  const grouped: Record<string, Feedback[]> = {};
  for (const fb of sorted) {
    (grouped[fb.deal_id] ??= []).push(fb);
  }
  return grouped;
}

export function DealFeedback({ feedback }: { feedback: Feedback[] }) {
  if (feedback.length === 0) {
    return null;
  }
  return (
    <ul className="flex flex-col gap-1 rounded-md bg-muted/50 p-2 text-sm">
      {feedback.map((fb, index) => (
        <li key={fb.id ?? index}>
          <span className="text-muted-foreground">
            {fb.reaction === "up" ? "👍" : "👎"} {dateFormat.format(new Date(fb.created_at))}
          </span>
          {fb.comment ? <span> · “{fb.comment}”</span> : <span className="text-muted-foreground"> · no comment</span>}
        </li>
      ))}
    </ul>
  );
}
