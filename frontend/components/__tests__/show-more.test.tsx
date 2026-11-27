import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { expect, test } from "vitest";

import { ShowMore } from "@/components/show-more";

test("the button says show more when closed and show less when open", async () => {
  render(
    <ShowMore count={3}>
      <p>Hidden deals</p>
    </ShowMore>,
  );
  const button = screen.getByRole("button");
  expect(button).not.toHaveAttribute("data-panel-open");
  expect(screen.getByText("Show more (3)")).toBeInTheDocument();
  expect(screen.getByText("Show less")).toHaveClass("hidden");

  await userEvent.click(button);
  expect(button).toHaveAttribute("data-panel-open");
  expect(screen.getByText("Hidden deals")).toBeInTheDocument();

  await userEvent.click(button);
  expect(button).not.toHaveAttribute("data-panel-open");
});
