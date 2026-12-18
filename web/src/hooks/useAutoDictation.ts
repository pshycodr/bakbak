import { useEffect, useState } from "react";

import { TIMINGS } from "@/constants/timings";
import { usePrefersReducedMotion } from "@/hooks/usePrefersReducedMotion";
import type { AutoDictationResult, AutoFrame, DictationSample } from "@/types";
import { getAutoState, getCompletedResult, getTotalDuration } from "@/utils";

function getIdleResult(sample: DictationSample): AutoDictationResult {
  return { phase: "idle", liveText: sample.raw, finalText: "", isComplete: false };
}

function createFrame(): AutoFrame {
  return { key: "", elapsed: 0 };
}

export function useAutoDictation(
  sample: DictationSample,
  runKey: number,
  isEnabled = true,
): AutoDictationResult {
  const isReduced = usePrefersReducedMotion();
  const [frame, setFrame] = useState<AutoFrame>(createFrame);
  const runSignature = `${sample.id}:${runKey}:${String(isEnabled)}:${String(isReduced)}`;
  const totalDuration = getTotalDuration(sample);

  useEffect(() => {
    if (!isEnabled || isReduced) {
      return () => undefined;
    }
    const startedAt = performance.now();
    const intervalId = window.setInterval(() => {
      const elapsed = performance.now() - startedAt;
      setFrame({ key: runSignature, elapsed });
      if (elapsed >= totalDuration) {
        window.clearInterval(intervalId);
      }
    }, TIMINGS.liveTickMs);
    return () => {
      window.clearInterval(intervalId);
    };
  }, [runSignature, isEnabled, isReduced, totalDuration]);

  if (!isEnabled) {
    return getIdleResult(sample);
  }
  if (isReduced) {
    return getCompletedResult(sample);
  }
  const elapsed = frame.key === runSignature ? frame.elapsed : 0;
  return getAutoState(elapsed, sample);
}
