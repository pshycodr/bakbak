import type { ReactElement } from "react";

import { ButtonLink } from "@/components/ui/ButtonLink";
import type { HeroActionsProps } from "@/types";
import { cn } from "@/utils";

export function HeroActions({ align = "left" }: HeroActionsProps): ReactElement {
  return (
    <div className={cn("mt-7 flex flex-wrap gap-3", align === "center" && "justify-center")}>
      <ButtonLink href="#install" variant="primary" size="lg">
        Download for Linux
      </ButtonLink>
      <ButtonLink href="#how-it-works" variant="light" size="lg">
        See how it works
      </ButtonLink>
    </div>
  );
}
