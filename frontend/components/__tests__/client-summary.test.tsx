import { expect, test } from "vitest";
import { render, screen } from "@testing-library/react";
import { ClientSummary } from "@/components/client-summary";
import type { ClientDetail } from "@/lib/api";

const detail: ClientDetail = {
  client: {
    id: "C-T1",
    name: "Test Client",
    budget_range: "",
    budget: 300000,
    budget_flexibility: "flexible",
    down_payment_pct: 0.2,
    cohost_fee_pct: 0.12,
    main_focus: "cash_flow",
    market_preferences: ["Poconos", "Florida"],
    avoid_markets: ["Charlotte"],
    setting_rank: { beach_coastal: 1, lake_mountain: 2, urban_hybrid: 3 },
    renovation_appetite: "light",
    wow_factors: ["views"],
    wants_turnkey: true,
    min_bedrooms: 4,
    notes: "Lives in NJ.",
    onboarded_at: "2026-01-01",
    preferred_market_ids: [],
    avoid_market_ids: [],
  },
  feedback: [],
  calls: [],
  signals: null,
  budget_limit: 330000,
  preferred_markets: ["Poconos", "Clearwater Area"],
  avoid_markets: [],
  unmatched_preferred: [],
  unmatched_avoid: ["Charlotte"],
};

test("summary shows the budget limit, fees, counts and fit preferences", () => {
  render(<ClientSummary detail={detail} eligibleCount={12} excludedCount={33} />);
  expect(screen.getByText("$300,000 flexible → limit $330,000")).toBeInTheDocument();
  expect(screen.getByText("20.0% / 12.0%")).toBeInTheDocument();
  expect(screen.getByText("12 eligible, 33 excluded")).toBeInTheDocument();
  expect(screen.getByText("Beach & coastal › Lake & mountain › Urban hybrid")).toBeInTheDocument();
  expect(screen.getByText("Views")).toBeInTheDocument();
});

test("summary shows resolved market names and flags names we do not cover", () => {
  render(<ClientSummary detail={detail} eligibleCount={12} excludedCount={33} />);
  expect(screen.getByText("Poconos, Clearwater Area")).toBeInTheDocument();
  expect(screen.getByText("Not in our markets: Charlotte")).toBeInTheDocument();
});
