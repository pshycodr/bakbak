import { useCallback, useEffect, useRef, useState } from "react";

import { beginHold, clearHoldAsync, createInitialSession, releaseHold } from "@/hooks/holdEngine";
import type { DictationSample, HoldContext, HoldSession, HoldToTalkResult } from "@/types";
import { sliceChars } from "@/utils";

export function useHoldToTalk(sample: DictationSample): HoldToTalkResult {
  const [session, setSession] = useState<HoldSession>(() => createInitialSession(sample.id));
  const isHoldingRef = useRef(false);
  const holdStartRef = useRef(0);
  const runIdRef = useRef(0);
  const timeoutsRef = useRef<number[]>([]);
  const intervalsRef = useRef<number[]>([]);

  const getContext = useCallback((): HoldContext => {
    return { isHoldingRef, holdStartRef, runIdRef, timeoutsRef, intervalsRef, setSession };
  }, []);

  useEffect(() => {
    const activeContext = getContext();
    return () => {
      clearHoldAsync(activeContext);
    };
  }, [getContext]);

  const startHold = useCallback((): void => {
    beginHold(getContext(), sample);
  }, [getContext, sample]);

  const endHold = useCallback((): void => {
    releaseHold(getContext(), sample);
  }, [getContext, sample]);

  const activeSession = session.sampleId === sample.id ? session : createInitialSession(sample.id);
  return {
    phase: activeSession.phase,
    liveText: sliceChars(sample.raw, activeSession.liveCount),
    finalText: sliceChars(sample.final, activeSession.finalCount),
    isHolding: activeSession.isHolding,
    startHold,
    endHold,
  };
}
