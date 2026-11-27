import { Badge } from "@/components/ui/badge";
import type { Flag } from "@/lib/api";

export function ClientFlags({ flags }: { flags: Flag[] }) {
  if (flags.length === 0) {
    return <p className="text-sm text-muted-foreground">No flags</p>;
  }
  return (
    <div className="flex flex-wrap gap-2">
      {flags.map((flag) => (
        <Badge key={`${flag.kind}-${flag.text}`} variant={flag.level === "warn" ? "destructive" : "secondary"}>
          {flag.text}
        </Badge>
      ))}
    </div>
  );
}
