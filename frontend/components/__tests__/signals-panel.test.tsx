import { render, screen } from "@testing-library/react";
import { expect, test } from "vitest";

import { SignalsPanel } from "@/components/signals-panel";
import type { components } from "@/lib/api-types";

const signals: components["schemas"]["ClientSignals"] = {
  preferred_settings: [],
  preferred_market_ids: ["M-01", "M-99"],
  avoided_market_ids: ["M-12"],
  wants_waterfront: null,
  wants_newer_build: null,
  avoid_party_markets: null,
  max_cash: null,
  deadline: null,
  feedback_reasons: [],
  evidence: [],
};

test("signals panel shows market names with ids", () => {
  render(<SignalsPanel signals={signals} marketNames={{ "M-01": "Poconos", "M-12": "Scottsdale" }} />);
  expect(screen.getByText("Poconos (M-01), M-99")).toBeInTheDocument();
  expect(screen.getByText("Scottsdale (M-12)")).toBeInTheDocument();
});
