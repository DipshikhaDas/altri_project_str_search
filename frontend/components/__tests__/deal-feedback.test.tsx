import { expect, test } from "vitest";
import { render, screen } from "@testing-library/react";
import { DealFeedback, feedbackByDeal } from "@/components/deal-feedback";
import type { Feedback } from "@/lib/api";

const fb = (id: number, deal_id: string, reaction: "up" | "down", created_at: string, comment: string | null): Feedback => ({
  id,
  client_id: "C-01",
  deal_id,
  reaction,
  comment,
  created_at,
});

test("groups feedback by deal, newest first, same-day ties by id", () => {
  const grouped = feedbackByDeal([
    fb(1, "D-101", "up", "2026-10-01", "Love the lanai"),
    fb(2, "D-102", "down", "2026-10-02", null),
    fb(3, "D-101", "down", "2026-10-05", "Too far from the beach"),
    fb(4, "D-101", "up", "2026-10-05", "Changed my mind"),
  ]);
  expect(grouped["D-101"].map((f) => f.id)).toEqual([4, 3, 1]);
  expect(grouped["D-102"].map((f) => f.id)).toEqual([2]);
});

test("shows each reaction with its date and comment", () => {
  render(
    <DealFeedback
      feedback={[fb(3, "D-101", "down", "2026-10-05", "Too far from the beach"), fb(1, "D-101", "up", "2026-10-01", null)]}
    />,
  );
  expect(screen.getByText("· “Too far from the beach”")).toBeInTheDocument();
  expect(screen.getByText(/Oct 5, 2026/)).toBeInTheDocument();
  expect(screen.getByText("· no comment")).toBeInTheDocument();
});

test("renders nothing without feedback", () => {
  const { container } = render(<DealFeedback feedback={[]} />);
  expect(container).toBeEmptyDOMElement();
});
