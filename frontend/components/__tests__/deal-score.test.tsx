import { expect, test } from "vitest";
import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { DealScore } from "@/components/deal-score";

const parts = [
  { key: "focus", points: 33.333, text: "CoC 8.7% on low revenue" },
  { key: "signal_market", points: 8, text: "Client asked about Bradenton." },
  { key: "disliked_market", points: -6, text: "Same market as D-137, which the client passed on" },
];

test("shows the score parts with signed points when opened", async () => {
  render(<DealScore score={35.333} parts={parts} />);
  expect(screen.queryByText("Client asked about Bradenton.")).not.toBeInTheDocument();

  await userEvent.click(screen.getByRole("button", { name: /show score/i }));

  const bradenton = screen.getByText("Client asked about Bradenton.").closest("tr")!;
  expect(within(bradenton).getByText("+8.0")).toBeInTheDocument();
  const disliked = screen.getByText(/which the client passed on/).closest("tr")!;
  expect(within(disliked).getByText("-6.0")).toBeInTheDocument();
  expect(within(disliked).getByText("Disliked market")).toBeInTheDocument();
  const total = screen.getByText("Total").closest("tr")!;
  expect(within(total).getByText("35.3")).toBeInTheDocument();
});
