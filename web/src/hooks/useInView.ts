import { useEffect, useRef, useState } from "react";

import type { UseInViewResult } from "@/types";

const DEFAULT_THRESHOLD = 0.05;

export function useInView(threshold: number = DEFAULT_THRESHOLD): UseInViewResult {
  const ref = useRef<HTMLDivElement | null>(null);
  const [isInView, setIsInView] = useState<boolean>(false);

  useEffect(() => {
    const node = ref.current;
    if (!node || typeof IntersectionObserver === "undefined") {
      setIsInView(true);
      return undefined;
    }

    const observer = new IntersectionObserver(
      (entries) => {
        const entry = entries[0];
        if (entry) {
          setIsInView(entry.isIntersecting);
        }
      },
      { threshold },
    );

    observer.observe(node);
    return () => {
      observer.disconnect();
    };
  }, [threshold]);

  return { ref, isInView };
}
