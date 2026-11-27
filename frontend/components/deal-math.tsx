"use client";

import { useState } from "react";
import { Button } from "@/components/ui/button";
import {
  Collapsible,
  CollapsibleContent,
  CollapsibleTrigger,
} from "@/components/ui/collapsible";
import type { RankedDeal } from "@/lib/api";
import { formatMoney, formatPercent, humanize } from "@/lib/format";

type Tiers = { low: number; mid: number; high: number };

const TIERS = ["low", "mid", "high"] as const;

function Row({
  label,
  detail,
  value,
}: {
  label: string;
  detail?: string;
  value: string;
}) {
  return (
    <tr>
      <td className="py-0.5 pr-3">{label}</td>
      <td className="py-0.5 pr-3 text-muted-foreground">{detail}</td>
      <td className="py-0.5 text-right tabular-nums">{value}</td>
    </tr>
  );
}

function TierRow({
  label,
  values,
  negate,
  bold,
}: {
  label: string;
  values: Tiers;
  negate?: boolean;
  bold?: boolean;
}) {
  return (
    <tr className={bold ? "border-t font-medium" : undefined}>
      <td className="py-0.5 pr-3">{label}</td>
      {TIERS.map((tier) => (
        <td key={tier} className="py-0.5 pl-3 text-right tabular-nums">
          {formatMoney(negate ? -values[tier] : values[tier])}
        </td>
      ))}
    </tr>
  );
}

function flat(value: number): Tiers {
  return { low: value, mid: value, high: value };
}

export function DealMath({ deal }: { deal: RankedDeal }) {
  const b = deal.breakdown;
  const n = deal.numbers;
  const price = formatMoney(deal.purchase_price);
  const [open, setOpen] = useState(false);
  return (
    <Collapsible open={open} onOpenChange={setOpen}>
      <CollapsibleTrigger render={<Button variant="secondary" size="sm" />}>
        {open ? "Hide Breakdown" : "Show Breakdown"}
      </CollapsibleTrigger>
      <CollapsibleContent className="mt-2 flex flex-col gap-3 rounded-md border p-3 text-sm">
        <table className="w-full">
          <tbody>
            <Row
              label="Down payment"
              detail={`${price} × ${formatPercent(b.down_payment_pct)}`}
              value={formatMoney(b.down_payment)}
            />
            <Row
              label="Closing costs"
              detail={`${price} × ${formatPercent(b.closing_cost_pct)}`}
              value={formatMoney(b.closing_costs)}
            />
            <Row
              label="Setup"
              detail={`${formatMoney(b.setup_cost)} + 10% buffer`}
              value={formatMoney(b.setup_with_buffer)}
            />
            <tr className="border-t font-medium">
              <td className="py-0.5 pr-3">Cash needed</td>
              <td />
              <td className="py-0.5 text-right tabular-nums">
                {formatMoney(n.cash_needed)}
              </td>
            </tr>
          </tbody>
        </table>
        <table className="w-full">
          <thead>
            <tr className="text-muted-foreground">
              <th className="text-left font-normal">Per year</th>
              {TIERS.map((tier) => (
                <th
                  key={tier}
                  className="pl-3 text-right font-normal capitalize"
                >
                  {tier}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            <TierRow label="Revenue" values={b.revenue} />
            <TierRow label="Operating costs" values={flat(b.opex)} negate />
            <TierRow
              label={`Co-host fee ${formatPercent(b.cohost_fee_pct)}`}
              values={b.cohost_fee}
              negate
            />
            <TierRow
              label="Debt service"
              values={flat(b.debt_service)}
              negate
            />
            <TierRow label="Cash flow" values={n.cash_flow} bold />
            <tr className="font-medium">
              <td className="py-0.5 pr-3">CoC (cash flow ÷ cash needed)</td>
              {TIERS.map((tier) => (
                <td key={tier} className="py-0.5 pl-3 text-right tabular-nums">
                  {formatPercent(n.coc[tier])}
                </td>
              ))}
            </tr>
          </tbody>
        </table>
        <p className="text-xs text-muted-foreground">
          Debt service: yearly payment on a 30-year loan of{" "}
          {formatMoney(b.loan_amount)} at {formatPercent(b.interest_rate)}.
        </p>
        <div className="border-t pt-2">
          <p className="font-medium">Other angles</p>
          <table className="w-full">
            <tbody>
              {deal.angles.map((angle) => (
                <tr key={angle.focus} className={angle.is_main ? "font-medium" : undefined}>
                  <td className="py-0.5 pr-3 whitespace-nowrap">{humanize(angle.focus)}</td>
                  <td className="py-0.5">
                    {angle.text}
                    {angle.is_main && <span className="text-muted-foreground"> (client&apos;s focus)</span>}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
          <p className="mt-1 text-xs text-muted-foreground">
            For reference only. Ranking uses the client&apos;s main focus.
          </p>
        </div>
      </CollapsibleContent>
    </Collapsible>
  );
}
