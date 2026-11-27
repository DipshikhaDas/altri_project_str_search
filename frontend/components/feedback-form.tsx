"use client";

import { useState, useTransition } from "react";
import { ThumbsDown, ThumbsUp } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Textarea } from "@/components/ui/textarea";
import type { submitFeedback } from "@/app/clients/[id]/actions";

type Reaction = "up" | "down";

export function FeedbackForm({
  clientId,
  dealId,
  onSubmit,
}: {
  clientId: string;
  dealId: string;
  onSubmit: typeof submitFeedback;
}) {
  const [comment, setComment] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [pending, startTransition] = useTransition();

  function send(reaction: Reaction) {
    startTransition(async () => {
      const result = await onSubmit({ clientId, dealId, reaction, comment });
      setError(result.error ?? null);
      if (!result.error) {
        setComment("");
      }
    });
  }

  return (
    <div className="flex flex-col gap-2">
      <Textarea
        aria-label="Comment"
        placeholder="Comment (optional)"
        maxLength={1000}
        value={comment}
        onChange={(event) => setComment(event.target.value)}
        disabled={pending}
      />
      <div className="flex items-center gap-2">
        <Button variant="outline" size="icon" aria-label="Thumbs up" disabled={pending} onClick={() => send("up")}>
          <ThumbsUp />
        </Button>
        <Button variant="outline" size="icon" aria-label="Thumbs down" disabled={pending} onClick={() => send("down")}>
          <ThumbsDown />
        </Button>
        {pending && <span className="text-sm text-muted-foreground">Saving…</span>}
        {error && <span role="alert" className="text-sm text-destructive">{error}</span>}
      </div>
    </div>
  );
}
