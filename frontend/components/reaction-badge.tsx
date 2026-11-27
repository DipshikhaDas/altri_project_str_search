import { ThumbsDown, ThumbsUp } from "lucide-react";

import { Badge } from "@/components/ui/badge";

export function ReactionBadge({ reaction }: { reaction: "up" | "down" }) {
  return reaction === "up" ? (
    <Badge className="bg-emerald-600 text-white">
      <ThumbsUp aria-hidden /> Liked
    </Badge>
  ) : (
    <Badge variant="destructive">
      <ThumbsDown aria-hidden /> Disliked
    </Badge>
  );
}
