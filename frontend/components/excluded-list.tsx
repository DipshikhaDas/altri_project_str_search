import { DealFeedback } from "@/components/deal-feedback";
import { ReactionBadge } from "@/components/reaction-badge";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Collapsible, CollapsibleContent, CollapsibleTrigger } from "@/components/ui/collapsible";
import type { ExcludedDeal, Feedback } from "@/lib/api";
import { humanize } from "@/lib/format";

export function ExcludedList({
  deals,
  feedback = {},
}: {
  deals: ExcludedDeal[];
  feedback?: Record<string, Feedback[]>;
}) {
  return (
    <Collapsible>
      <CollapsibleTrigger render={<Button variant="outline" />}>Excluded deals ({deals.length})</CollapsibleTrigger>
      <CollapsibleContent>
        <ul className="mt-3 flex flex-col divide-y rounded-lg border">
          {deals.map((deal) => (
            <li key={deal.deal_id} className="p-3 text-sm">
              <div className="flex flex-wrap items-center gap-2">
                <span className="font-medium">{deal.deal_id}</span>
                <span>
                  {deal.address}, {deal.city}, {deal.state}
                </span>
                {deal.near_miss && <Badge variant="secondary">Near miss: {deal.near_miss}</Badge>}
                {deal.last_reaction && <ReactionBadge reaction={deal.last_reaction} />}
              </div>
              <ul className="mt-1 flex flex-col gap-1">
                {deal.reasons.map((reason) => (
                  <li key={reason.rule} className="flex flex-wrap items-center gap-2">
                    <Badge variant="outline">{humanize(reason.rule)}</Badge>
                    <span>{reason.text}</span>
                  </li>
                ))}
              </ul>
              {feedback[deal.deal_id] && (
                <div className="mt-2">
                  <DealFeedback feedback={feedback[deal.deal_id]} />
                </div>
              )}
              {deal.notes.length > 0 && (
                <ul className="mt-1 list-disc pl-5 text-muted-foreground">
                  {deal.notes.map((note, index) => (
                    <li key={index}>{note}</li>
                  ))}
                </ul>
              )}
            </li>
          ))}
        </ul>
      </CollapsibleContent>
    </Collapsible>
  );
}
