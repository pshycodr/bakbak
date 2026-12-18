import { useCallback, useEffect, useRef, useState } from "react";

import { TIMINGS } from "@/constants/timings";
import type { CopyResult } from "@/types";

export function useCopy(): CopyResult {
  const [isCopied, setIsCopied] = useState(false);
  const timeoutRef = useRef(0);

  useEffect(() => {
    return () => {
      window.clearTimeout(timeoutRef.current);
    };
  }, []);

  const copy = useCallback((text: string): void => {
    const markCopied = (): void => {
      setIsCopied(true);
      window.clearTimeout(timeoutRef.current);
      timeoutRef.current = window.setTimeout(() => {
        setIsCopied(false);
      }, TIMINGS.copyFeedbackMs);
    };
    navigator.clipboard
      .writeText(text)
      .then(markCopied)
      .catch(() => undefined);
  }, []);

  return { isCopied, copy };
}
