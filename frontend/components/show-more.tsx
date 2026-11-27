import type { ReactNode } from "react";

import { Button } from "@/components/ui/button";
import {
  Collapsible,
  CollapsibleContent,
  CollapsibleTrigger,
} from "@/components/ui/collapsible";

export function ShowMore({
  count,
  children,
}: {
  count: number;
  children: ReactNode;
}) {
  return (
    <Collapsible>
      <CollapsibleTrigger
        className="group"
        render={<Button variant="outline" />}
      >
        <span className="group-data-[panel-open]:hidden">
          Show more ({count})
        </span>
        <span className="hidden group-data-[panel-open]:inline">Show less</span>
      </CollapsibleTrigger>
      <CollapsibleContent className="mt-4">{children}</CollapsibleContent>
    </Collapsible>
  );
}
