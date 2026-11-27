import Link from "next/link";
import { ClientFlags } from "@/components/client-flags";
import { ClientSummary } from "@/components/client-summary";
import { DealCard } from "@/components/deal-card";
import { feedbackByDeal } from "@/components/deal-feedback";
import { ExcludedList } from "@/components/excluded-list";
import { GenerateSignalsButton } from "@/components/generate-signals-button";
import { MarketCards } from "@/components/market-cards";
import { ShowMore } from "@/components/show-more";
import { SignalsPanel } from "@/components/signals-panel";
import {
  getClient,
  getAllMarkets,
  getMarkets,
  getRecommendations,
  type Feedback,
  type RankedDeal,
} from "@/lib/api";
import { generateSignals, submitFeedback } from "./actions";

export const dynamic = "force-dynamic";

const VISIBLE_DEALS = 5;

function Section({
  title,
  children,
}: {
  title: string;
  children: React.ReactNode;
}) {
  return (
    <section className="flex flex-col gap-3">
      <h2 className="text-lg font-semibold">{title}</h2>
      {children}
    </section>
  );
}

function DealList({
  deals,
  clientId,
  feedback,
}: {
  deals: RankedDeal[];
  clientId: string;
  feedback: Record<string, Feedback[]>;
}) {
  return (
    <div className="flex flex-col gap-4">
      {deals.map((deal) => (
        <DealCard
          key={deal.deal_id}
          deal={deal}
          clientId={clientId}
          onFeedback={submitFeedback}
          feedback={feedback[deal.deal_id]}
        />
      ))}
    </div>
  );
}

export default async function ClientPage({
  params,
}: {
  params: Promise<{ id: string }>;
}) {
  const { id } = await params;
  const [detail, recommendations, markets, allMarkets] = await Promise.all([
    getClient(id),
    getRecommendations(id),
    getMarkets(id),
    getAllMarkets(),
  ]);
  const marketNames = Object.fromEntries(
    allMarkets.map((market) => [market.id, market.name]),
  );
  const unreviewed = recommendations.ranked.filter(
    (deal) => deal.last_reaction === null,
  );
  const reviewed = recommendations.ranked.filter(
    (deal) => deal.last_reaction !== null,
  );
  const visible = unreviewed.slice(0, VISIBLE_DEALS);
  const hidden = unreviewed.slice(VISIBLE_DEALS);
  const feedback = feedbackByDeal(detail.feedback);
  const marketFinder = recommendations.client_flags.find(
    (flag) => flag.kind === "market_finder",
  );

  return (
    <main className="mx-auto flex w-full max-w-5xl flex-col gap-8 p-6">
      <div>
        <Link
          href="/"
          className="text-sm text-muted-foreground hover:underline"
        >
          ← All clients
        </Link>
        <h1 className="text-2xl font-semibold">
          {detail.client.name}{" "}
          <span className="text-muted-foreground">({detail.client.id})</span>
        </h1>
      </div>
      <Section title="Client summary">
        <ClientSummary
          detail={detail}
          eligibleCount={recommendations.ranked.length}
          excludedCount={recommendations.excluded.length}
        />
      </Section>
      <Section title="AI Extracted Signals">
        <GenerateSignalsButton
          clientId={id}
          hasSignals={detail.signals !== null}
          onGenerate={generateSignals}
        />
        <SignalsPanel signals={detail.signals} marketNames={marketNames} />
      </Section>
      <Section title="Client flags">
        <ClientFlags flags={recommendations.client_flags} />
      </Section>
      <Section title="Market suggestions">
        {marketFinder && (
          <p className="text-sm font-medium text-amber-700">
            {marketFinder.text}
          </p>
        )}
        <MarketCards
          suggestions={markets}
          highlighted={marketFinder !== undefined}
        />
      </Section>
      <Section title={`Ranked deals (${unreviewed.length})`}>
        {unreviewed.length === 0 && (
          <p className="text-sm text-muted-foreground">No unreviewed deals</p>
        )}
        <DealList deals={visible} clientId={id} feedback={feedback} />
        {hidden.length > 0 && (
          <ShowMore count={hidden.length}>
            <DealList deals={hidden} clientId={id} feedback={feedback} />
          </ShowMore>
        )}
      </Section>
      <Section title={`Already reviewed (${reviewed.length})`}>
        {reviewed.length === 0 && (
          <p className="text-sm text-muted-foreground">Nothing reviewed yet</p>
        )}
        <DealList deals={reviewed} clientId={id} feedback={feedback} />
      </Section>
      <Section title="Excluded deals">
        <ExcludedList deals={recommendations.excluded} feedback={feedback} />
      </Section>
    </main>
  );
}
