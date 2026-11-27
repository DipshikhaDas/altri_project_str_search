import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { DealFeedback } from "@/components/deal-feedback";
import { DealMath } from "@/components/deal-math";
import { DealScore } from "@/components/deal-score";
import { FeedbackForm } from "@/components/feedback-form";
import { ReactionBadge } from "@/components/reaction-badge";
import type { submitFeedback } from "@/app/clients/[id]/actions";
import type { Feedback, RankedDeal } from "@/lib/api";
import { formatMoney, formatPercent, formatScore } from "@/lib/format";

export function DealCard({
  deal,
  clientId,
  onFeedback,
  feedback = [],
}: {
  deal: RankedDeal;
  clientId: string;
  onFeedback: typeof submitFeedback;
  feedback?: Feedback[];
}) {
  const { coc } = deal.numbers;
  return (
    <Card>
      <CardHeader>
        <CardTitle className="flex items-center justify-between gap-2">
          <span>
            {deal.address}, {deal.city}, {deal.state}
          </span>
          <span className="flex shrink-0 items-center gap-2">
            <Badge variant="outline" className="tabular-nums">
              Score {formatScore(deal.score)}
            </Badge>
            {deal.last_reaction && <ReactionBadge reaction={deal.last_reaction} />}
          </span>
        </CardTitle>
        <CardDescription>
          {deal.deal_id} · {deal.market_name ?? "Unknown market"}
        </CardDescription>
      </CardHeader>
      <CardContent className="flex flex-col gap-3">
        <dl className="grid grid-cols-2 gap-2 text-sm">
          <div>
            <dt className="text-muted-foreground">Cash needed</dt>
            <dd className="font-medium">{formatMoney(deal.numbers.cash_needed)}</dd>
          </div>
          <div>
            <dt className="text-muted-foreground">CoC low / mid / high</dt>
            <dd className="font-medium">
              {`${formatPercent(coc.low)} / ${formatPercent(coc.mid)} / ${formatPercent(coc.high)}`}
            </dd>
          </div>
        </dl>
        <div className="flex flex-wrap gap-2">
          <DealMath deal={deal} />
          <DealScore score={deal.score} parts={deal.score_parts} />
        </div>
        <p className="text-sm">{deal.explanation}</p>
        <DealFeedback feedback={feedback} />
        {deal.flags.length > 0 && (
          <div className="flex flex-wrap gap-1">
            {deal.flags.map((flag) => (
              <Badge key={`${flag.kind}-${flag.text}`} variant={flag.level === "warn" ? "destructive" : "secondary"}>
                {flag.text}
              </Badge>
            ))}
          </div>
        )}
        {deal.notes.length > 0 && (
          <ul className="list-disc pl-5 text-sm text-muted-foreground">
            {deal.notes.map((note, index) => (
              <li key={index}>{note}</li>
            ))}
          </ul>
        )}
        {deal.last_reaction === null && (
          <FeedbackForm clientId={clientId} dealId={deal.deal_id} onSubmit={onFeedback} />
        )}
      </CardContent>
    </Card>
  );
}
