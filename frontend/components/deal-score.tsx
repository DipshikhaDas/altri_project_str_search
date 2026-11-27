"use client";

import { useState } from "react";
import { Button } from "@/components/ui/button";
import {
  Collapsible,
  CollapsibleContent,
  CollapsibleTrigger,
} from "@/components/ui/collapsible";
import type { RankedDeal } from "@/lib/api";
import { formatScore, humanize } from "@/lib/format";

function signed(points: number): string {
  return `${points > 0 ? "+" : ""}${formatScore(points)}`;
}

export function DealScore({
  score,
  parts,
}: {
  score: number;
  parts: RankedDeal["score_parts"];
}) {
  const [open, setOpen] = useState(false);
  return (
    <Collapsible open={open} onOpenChange={setOpen}>
      <CollapsibleTrigger render={<Button variant="secondary" size="sm" />}>
        {open ? "Hide Score" : "Show Score"}
      </CollapsibleTrigger>
      <CollapsibleContent className="mt-2 rounded-md border p-3 text-sm">
        <table className="w-full">
          <tbody>
            {parts.map((part) => (
              <tr key={part.key}>
                <td className="py-0.5 pr-3 align-top whitespace-nowrap">{humanize(part.key)}</td>
                <td className="py-0.5 pr-3 text-muted-foreground">{part.text}</td>
                <td
                  className={`py-0.5 text-right align-top tabular-nums ${part.points < 0 ? "text-destructive" : ""}`}
                >
                  {signed(part.points)}
                </td>
              </tr>
            ))}
            <tr className="border-t font-medium">
              <td className="py-0.5 pr-3">Total</td>
              <td />
              <td className="py-0.5 text-right tabular-nums">{formatScore(score)}</td>
            </tr>
          </tbody>
        </table>
      </CollapsibleContent>
    </Collapsible>
  );
}
