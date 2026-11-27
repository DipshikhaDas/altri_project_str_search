import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import type { MarketSuggestion } from "@/lib/api";
import { formatSetting } from "@/lib/format";
import { cn } from "@/lib/utils";

export function MarketCards({
  suggestions,
  highlighted,
}: {
  suggestions: MarketSuggestion[];
  highlighted: boolean;
}) {
  return (
    <div className="grid gap-4 md:grid-cols-3">
      {suggestions.map((market) => (
        <Card key={market.market_id} className={cn(highlighted && "ring-2 ring-amber-500")}>
          <CardHeader>
            <CardTitle>{market.name}</CardTitle>
            <CardDescription>
              {formatSetting(market.setting)} · {market.eligible_count} eligible
            </CardDescription>
          </CardHeader>
          <CardContent>
            <ul className="list-disc pl-5 text-sm">
              {market.reasons.map((reason, index) => (
                <li key={index}>{reason}</li>
              ))}
            </ul>
          </CardContent>
        </Card>
      ))}
    </div>
  );
}
