import { expect, test, vi } from "vitest";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { DealCard } from "@/components/deal-card";
import type { RankedDeal } from "@/lib/api";

const fixtureDeal: RankedDeal = {
  deal_id: "D-101",
  address: "1274 Quail Rd",
  city: "Seminole",
  state: "FL",
  market_id: "M-03",
  market_name: "Gulf Coast",
  purchase_price: 836500,
  bedrooms: 4,
  turnkey: true,
  highlights: ["Screened lanai"],
  numbers: {
    cash_needed: 304595,
    debt_service: 52085.02,
    cash_flow: { low: 27414.98, mid: 27414.98, high: 27414.98 },
    coc: { low: 0.09, mid: 0.09, high: 0.09 },
  },
  last_reaction: null,
  notes: [],
  breakdown: {
    down_payment_pct: 0.2,
    down_payment: 167300,
    closing_cost_pct: 0.03,
    closing_costs: 25095,
    setup_cost: 102000,
    setup_with_buffer: 112200,
    loan_amount: 669200,
    interest_rate: 0.07,
    debt_service: 52085.02,
    revenue: { low: 120000, mid: 120000, high: 120000 },
    opex: 26100,
    cohost_fee_pct: 0.12,
    cohost_fee: { low: 14400, mid: 14400, high: 14400 },
  },
  angles: [
    { focus: "cash_flow", text: "CoC 9.0% on low revenue", is_main: true },
    { focus: "tax_savings", text: "Tax savings $93.8K, 30.8% of cash", is_main: false },
    { focus: "appreciation", text: "Equity growth 13.7% of cash per year", is_main: false },
    { focus: "lifestyle", text: "Beach & coastal (client's #2), cash flow $27.4K on low revenue", is_main: false },
  ],
  score: 42,
  score_parts: [],
  explanation: "Cash flow $27.4K at 9.0% CoC",
  flags: [],
};

test("deal card shows numbers and explanation", () => {
  render(<DealCard deal={fixtureDeal} clientId="C-01" onFeedback={vi.fn()} />);
  expect(screen.getByText("$304,595")).toBeInTheDocument();
  expect(screen.getByText(/9\.0%.*9\.0%.*9\.0%/)).toBeInTheDocument();
  expect(screen.getByText(fixtureDeal.explanation)).toBeInTheDocument();
});

test("deal card shows the score", () => {
  render(<DealCard deal={{ ...fixtureDeal, score: 49.27 }} clientId="C-01" onFeedback={vi.fn()} />);
  expect(screen.getByText("Score 49.3")).toBeInTheDocument();
});

test("reviewed deal shows the reaction and no feedback form", () => {
  render(
    <DealCard
      deal={{ ...fixtureDeal, last_reaction: "down" }}
      clientId="C-01"
      onFeedback={vi.fn()}
    />,
  );
  expect(screen.getByText("Disliked")).toBeInTheDocument();
  expect(
    screen.queryByRole("button", { name: /thumbs/i }),
  ).not.toBeInTheDocument();
  expect(screen.queryByRole("textbox")).not.toBeInTheDocument();
});

test("unreviewed deal shows the feedback form and no reaction", () => {
  render(<DealCard deal={fixtureDeal} clientId="C-01" onFeedback={vi.fn()} />);
  expect(
    screen.getByRole("button", { name: /thumbs up/i }),
  ).toBeInTheDocument();
  expect(screen.queryByText(/Liked|Disliked/)).not.toBeInTheDocument();
});

test("reviewed deal shows the client's comment", () => {
  const comment = {
    id: 9,
    client_id: "C-01",
    deal_id: "D-101",
    reaction: "down" as const,
    comment: "Backyard feels too small",
    created_at: "2026-10-06",
  };
  render(
    <DealCard
      deal={{ ...fixtureDeal, last_reaction: "down" }}
      clientId="C-01"
      onFeedback={vi.fn()}
      feedback={[comment]}
    />,
  );
  expect(screen.getByText("· “Backyard feels too small”")).toBeInTheDocument();
});

test("show breakdown reveals how cash needed and cash flow add up", async () => {
  render(<DealCard deal={fixtureDeal} clientId="C-01" onFeedback={vi.fn()} />);
  expect(screen.queryByText("Down payment")).not.toBeInTheDocument();
  await userEvent.click(screen.getByRole("button", { name: "Show Breakdown" }));
  expect(screen.getByText("$836,500 × 20.0%")).toBeInTheDocument();
  expect(screen.getByText("$102,000 + 10% buffer")).toBeInTheDocument();
  expect(screen.getByText("$112,200")).toBeInTheDocument();
  expect(screen.getByText("Co-host fee 12.0%")).toBeInTheDocument();
  expect(screen.getAllByText("-$52,085")).toHaveLength(3);
  expect(
    screen.getByText(/30-year loan of \$669,200 at 7\.0%/),
  ).toBeInTheDocument();
});

test("breakdown button toggles between show and hide", async () => {
  render(<DealCard deal={fixtureDeal} clientId="C-01" onFeedback={vi.fn()} />);
  await userEvent.click(screen.getByRole("button", { name: "Show Breakdown" }));
  expect(screen.getByText("Down payment")).toBeInTheDocument();
  await userEvent.click(screen.getByRole("button", { name: "Hide Breakdown" }));
  expect(screen.getByRole("button", { name: "Show Breakdown" })).toBeInTheDocument();
  expect(screen.queryByText("Down payment")).not.toBeInTheDocument();
});

test("breakdown shows the deal under every focus and marks the client's", async () => {
  render(<DealCard deal={fixtureDeal} clientId="C-01" onFeedback={vi.fn()} />);
  await userEvent.click(screen.getByRole("button", { name: "Show Breakdown" }));
  expect(screen.getByText("Other angles")).toBeInTheDocument();
  expect(screen.getByText("Tax savings $93.8K, 30.8% of cash")).toBeInTheDocument();
  expect(screen.getByText("Equity growth 13.7% of cash per year")).toBeInTheDocument();
  expect(screen.getByText("(client's focus)").closest("td")).toHaveTextContent("CoC 9.0% on low revenue");
  expect(screen.getByText(/Ranking uses the client's main focus/)).toBeInTheDocument();
});
