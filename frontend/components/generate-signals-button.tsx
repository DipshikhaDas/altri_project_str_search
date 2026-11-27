"use client";

import { useState, useTransition } from "react";
import { Sparkles } from "lucide-react";
import { Button } from "@/components/ui/button";
import type { generateSignals } from "@/app/clients/[id]/actions";

export function GenerateSignalsButton({
  clientId,
  hasSignals,
  onGenerate,
}: {
  clientId: string;
  hasSignals: boolean;
  onGenerate: typeof generateSignals;
}) {
  const [error, setError] = useState<string | null>(null);
  const [pending, startTransition] = useTransition();

  function generate() {
    setError(null);
    startTransition(async () => {
      const result = await onGenerate(clientId);
      setError(result.error ?? null);
    });
  }

  return (
    <div className="flex items-center gap-3">
      <Button variant="outline" size="sm" disabled={pending} onClick={generate}>
        <Sparkles aria-hidden />
        {pending ? "Generating…" : hasSignals ? "Regenerate signals" : "Generate signals"}
      </Button>
      {error && (
        <span role="alert" className="text-sm text-destructive">
          {error}
        </span>
      )}
    </div>
  );
}
