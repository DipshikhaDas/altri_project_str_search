import { expect, test } from "vitest";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { ExcludedList } from "@/components/excluded-list";
import type { ExcludedDeal } from "@/lib/api";

const excluded: ExcludedDeal = {
  deal_id: "D-135",
  address: "9 Lake Rd",
  city: "Lake Harmony",
  state: "PA",
  market_id: "M-01",
  market_name: "Poconos",
  purchase_price: 500000,
  bedrooms: null,
  turnkey: false,
  highlights: [],
  numbers: {
    cash_needed: 100000,
    debt_service: 30000,
    cash_flow: { low: 1, mid: 2, high: 3 },
    coc: { low: 0.01, mid: 0.02, high: 0.03 },
  },
  last_reaction: null,
  notes: ["Bedrooms not in data. Bed / Bath (projected): 5 / 3"],
  rules: ["bedrooms_unknown", "does_not_pencil"],
  reasons: [
    { rule: "bedrooms_unknown", text: "Bedroom count not in the data, client needs 4" },
    { rule: "does_not_pencil", text: "CoC on low revenue 1.0%, needs 3.0%" },
  ],
  near_miss: null,
};

test("excluded rows show deal notes", async () => {
  render(<ExcludedList deals={[excluded]} />);
  await userEvent.click(screen.getByRole("button", { name: /Excluded deals/ }));
  expect(screen.getByText(excluded.notes[0])).toBeInTheDocument();
});

test("excluded rows show each broken rule with its numbers", async () => {
  render(<ExcludedList deals={[excluded]} />);
  await userEvent.click(screen.getByRole("button", { name: /Excluded deals/ }));
  expect(screen.getByText("Bedrooms unknown")).toBeInTheDocument();
  expect(screen.getByText("Bedroom count not in the data, client needs 4")).toBeInTheDocument();
  expect(screen.getByText("CoC on low revenue 1.0%, needs 3.0%")).toBeInTheDocument();
});

test("excluded rows show the client's comments", async () => {
  const comment = {
    id: 1,
    client_id: "C-01",
    deal_id: "D-135",
    reaction: "up" as const,
    comment: "Love the lake, shame about the price",
    created_at: "2026-10-06",
  };
  render(<ExcludedList deals={[{ ...excluded, last_reaction: "up" }]} feedback={{ "D-135": [comment] }} />);
  await userEvent.click(screen.getByRole("button", { name: /Excluded deals/ }));
  expect(screen.getByText("· “Love the lake, shame about the price”")).toBeInTheDocument();
});
