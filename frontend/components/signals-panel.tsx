import type { components } from "@/lib/api-types";
import { formatMoney, formatSetting, humanize } from "@/lib/format";

type Signals = components["schemas"]["ClientSignals"];
type Evidence = components["schemas"]["Evidence"];

function yesNo(value: boolean): string {
  return value ? "Yes" : "No";
}

function marketList(
  ids: string[],
  marketNames: Record<string, string>,
): string | null {
  const labels = ids.map((id) =>
    marketNames[id] ? `${marketNames[id]} (${id})` : id,
  );
  return labels.join(", ") || null;
}

function signalRows(
  signals: Signals,
  marketNames: Record<string, string>,
): [keyof Signals, string, string | null][] {
  return [
    [
      "preferred_settings",
      "Preferred settings",
      signals.preferred_settings.map(formatSetting).join(", ") || null,
    ],
    [
      "preferred_market_ids",
      "Preferred markets",
      marketList(signals.preferred_market_ids, marketNames),
    ],
    [
      "avoided_market_ids",
      "Avoided markets",
      marketList(signals.avoided_market_ids, marketNames),
    ],
    [
      "wants_waterfront",
      "Wants waterfront",
      signals.wants_waterfront === null
        ? null
        : yesNo(signals.wants_waterfront),
    ],
    [
      "wants_newer_build",
      "Wants newer build",
      signals.wants_newer_build === null
        ? null
        : yesNo(signals.wants_newer_build),
    ],
    [
      "avoid_party_markets",
      "Avoids party markets",
      signals.avoid_party_markets === null
        ? null
        : yesNo(signals.avoid_party_markets),
    ],
    [
      "max_cash",
      "Max cash",
      signals.max_cash === null ? null : formatMoney(signals.max_cash),
    ],
    ["deadline", "Deadline", signals.deadline],
    [
      "feedback_reasons",
      "Feedback reasons",
      signals.feedback_reasons
        .map(
          (r) =>
            `${r.deal_id}: ${r.reason}${r.counts_against_deal ? " (counts against deal)" : ""}`,
        )
        .join("; ") || null,
    ],
  ];
}

function Quotes({
  evidence,
  showSignal = false,
}: {
  evidence: Evidence[];
  showSignal?: boolean;
}) {
  if (evidence.length === 0) {
    return null;
  }
  return (
    <ul className="mt-1 flex flex-col gap-1">
      {evidence.map((item) => (
        <li
          key={`${item.signal}-${item.quote}`}
          className="text-muted-foreground"
        >
          {showSignal && `${humanize(item.signal)}: `}
          <q>{item.quote}</q> ({item.source}, {item.date})
        </li>
      ))}
    </ul>
  );
}

export function SignalsPanel({
  signals,
  marketNames,
}: {
  signals: Signals | null;
  marketNames: Record<string, string>;
}) {
  if (signals === null) {
    return <p className="text-sm text-muted-foreground">No signals yet</p>;
  }
  const rows = signalRows(signals, marketNames).filter(
    ([, , value]) => value !== null,
  );
  const keys = new Set<string>(rows.map(([key]) => key));
  const otherEvidence = signals.evidence.filter(
    (item) => !keys.has(item.signal),
  );
  return (
    <dl className="flex flex-col gap-3 text-sm">
      {rows.map(([key, label, value]) => (
        <div key={key}>
          <dt className="font-xl font-bold">{label}</dt>
          <dd>
            {value}
            <Quotes
              evidence={signals.evidence.filter((item) => item.signal === key)}
            />
          </dd>
        </div>
      ))}
      {otherEvidence.length > 0 && (
        <div>
          <dt className="font-xl font-bold">Other evidence</dt>
          <dd>
            <Quotes evidence={otherEvidence} showSignal />
          </dd>
        </div>
      )}
    </dl>
  );
}
