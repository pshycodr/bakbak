import { useEffect, useState } from "react";

export function useCycle(length: number, intervalMs: number, isActive: boolean): number {
  const [index, setIndex] = useState<number>(0);

  useEffect(() => {
    if (!isActive || length <= 1) {
      return undefined;
    }
    const timer = window.setInterval(() => {
      setIndex((prev) => (prev + 1) % length);
    }, intervalMs);

    return () => {
      window.clearInterval(timer);
    };
  }, [isActive, intervalMs, length]);

  return index;
}
