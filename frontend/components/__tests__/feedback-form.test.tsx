import { expect, test, vi } from "vitest";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { FeedbackForm } from "@/components/feedback-form";

test("feedback form calls its action with reaction and comment", async () => {
  const onSubmit = vi.fn().mockResolvedValue({});
  render(<FeedbackForm clientId="C-01" dealId="D-101" onSubmit={onSubmit} />);
  await userEvent.type(screen.getByRole("textbox"), "Too far");
  await userEvent.click(screen.getByRole("button", { name: /thumbs down/i }));
  expect(onSubmit).toHaveBeenCalledWith({ clientId: "C-01", dealId: "D-101", reaction: "down", comment: "Too far" });
});

test("feedback form shows the returned error and keeps the comment", async () => {
  const onSubmit = vi.fn().mockResolvedValue({ error: "Could not reach the server" });
  render(<FeedbackForm clientId="C-01" dealId="D-101" onSubmit={onSubmit} />);
  await userEvent.type(screen.getByRole("textbox"), "Too far");
  await userEvent.click(screen.getByRole("button", { name: /thumbs up/i }));
  expect(await screen.findByRole("alert")).toHaveTextContent("Could not reach the server");
  expect(screen.getByRole("textbox")).toHaveValue("Too far");
});
