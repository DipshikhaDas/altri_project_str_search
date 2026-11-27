import { expect, test, vi } from "vitest";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { GenerateSignalsButton } from "@/components/generate-signals-button";

test("label depends on whether signals exist", () => {
  const { rerender } = render(<GenerateSignalsButton clientId="C-01" hasSignals={false} onGenerate={vi.fn()} />);
  expect(screen.getByRole("button", { name: "Generate signals" })).toBeInTheDocument();
  rerender(<GenerateSignalsButton clientId="C-01" hasSignals onGenerate={vi.fn()} />);
  expect(screen.getByRole("button", { name: "Regenerate signals" })).toBeInTheDocument();
});

test("calls the action for this client and shows no error on success", async () => {
  const onGenerate = vi.fn().mockResolvedValue({});
  render(<GenerateSignalsButton clientId="C-05" hasSignals={false} onGenerate={onGenerate} />);
  await userEvent.click(screen.getByRole("button", { name: "Generate signals" }));
  expect(onGenerate).toHaveBeenCalledWith("C-05");
  expect(screen.queryByRole("alert")).not.toBeInTheDocument();
});

test("shows Something went wrong when generation fails", async () => {
  const onGenerate = vi.fn().mockResolvedValue({ error: "Something went wrong" });
  render(<GenerateSignalsButton clientId="C-01" hasSignals={false} onGenerate={onGenerate} />);
  await userEvent.click(screen.getByRole("button", { name: "Generate signals" }));
  expect(await screen.findByRole("alert")).toHaveTextContent("Something went wrong");
});
