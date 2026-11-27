import type { ClientDetail } from "@/lib/api";
import {
  formatMoney,
  formatPercent,
  formatSetting,
  humanize,
} from "@/lib/format";

function Item({
  label,
  children,
  wide,
}: {
  label: string;
  children: React.ReactNode;
  wide?: boolean;
}) {
  return (
    <div className={wide ? "col-span-2" : undefined}>
      <dt className="text-foreground/70 font-bold">{label}</dt>
      <dd>{children}</dd>
    </div>
  );
}

function Markets({
  names,
  unmatched,
  empty,
}: {
  names: string[];
  unmatched: string[];
  empty: string;
}) {
  return (
    <>
      {names.join(", ") || empty}
      {unmatched.length > 0 && (
        <span className="block text-xs text-amber-700">
          Not in our markets: {unmatched.join(", ")}
        </span>
      )}
    </>
  );
}

export function ClientSummary({
  detail,
  eligibleCount,
  excludedCount,
}: {
  detail: ClientDetail;
  eligibleCount: number;
  excludedCount: number;
}) {
  const { client } = detail;
  const settings = Object.entries(client.setting_rank)
    .sort(([, a], [, b]) => (a ?? 0) - (b ?? 0))
    .map(([setting]) => formatSetting(setting));
  const budget = `${formatMoney(client.budget)} ${client.budget_flexibility}`;

  return (
    <dl className="grid grid-cols-2 gap-x-6 gap-y-3 text-sm md:grid-cols-4">
      <Item label="Focus">{humanize(client.main_focus)}</Item>
      <Item label="Budget">
        {client.budget_flexibility === "flexible"
          ? `${budget} → limit ${formatMoney(detail.budget_limit)}`
          : budget}
      </Item>
      <Item label="Down payment / co-host fee">
        {formatPercent(client.down_payment_pct)} /{" "}
        {formatPercent(client.cohost_fee_pct)}
      </Item>
      <Item label="Deals">
        {eligibleCount} eligible, {excludedCount} excluded
      </Item>
      <Item label="Min bedrooms">{client.min_bedrooms}</Item>
      <Item label="Wants turnkey">{client.wants_turnkey ? "Yes" : "No"}</Item>
      <Item label="Renovation appetite">
        {humanize(client.renovation_appetite)}
      </Item>
      <Item label="Wow factors">
        {client.wow_factors.map(humanize).join(", ") || "None"}
      </Item>
      <Item label="Setting rank" wide>
        {settings.join(" › ")}
      </Item>
      <Item label="Preferred markets" wide>
        <Markets
          names={detail.preferred_markets}
          unmatched={detail.unmatched_preferred}
          empty="No preference"
        />
      </Item>
      <Item label="Avoid markets" wide>
        <Markets
          names={detail.avoid_markets}
          unmatched={detail.unmatched_avoid}
          empty="None"
        />
      </Item>
      <Item label="Notes" wide>
        {client.notes}
      </Item>
    </dl>
  );
}
