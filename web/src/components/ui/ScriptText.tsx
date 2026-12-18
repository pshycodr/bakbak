import type { ReactElement } from "react";

import { SCRIPT_FONT_CLASS } from "@/constants/scripts";
import type { ScriptTextProps } from "@/types";
import { cn } from "@/utils";

export function ScriptText({ font, children, className }: ScriptTextProps): ReactElement {
  return <span className={cn(SCRIPT_FONT_CLASS[font], className)}>{children}</span>;
}
