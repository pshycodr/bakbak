import { TIMINGS } from "@/constants/timings";
import type { DictationSample, HoldContext, HoldSession } from "@/types";
import { countChars, getReleaseState } from "@/utils";

export function createInitialSession(sampleId: string): HoldSession {
  return { sampleId, phase: "idle", isHolding: false, liveCount: 0, finalCount: 0 };
}

export function clearHoldAsync(context: HoldContext): void {
  context.timeoutsRef.current.forEach((id) => window.clearTimeout(id));
  context.intervalsRef.current.forEach((id) => window.clearInterval(id));
  context.timeoutsRef.current = [];
  context.intervalsRef.current = [];
}

export function beginHold(context: HoldContext, sample: DictationSample): void {
  clearHoldAsync(context);
  context.runIdRef.current += 1;
  context.isHoldingRef.current = true;
  context.holdStartRef.current = performance.now();
  const rawChars = countChars(sample.raw);
  context.setSession({
    sampleId: sample.id,
    phase: "listening",
    isHolding: true,
    liveCount: 1,
    finalCount: 0,
  });
  const intervalId = window.setInterval(() => {
    const progress = Math.min(
      1,
      (performance.now() - context.holdStartRef.current) / TIMINGS.liveTypeMs,
    );
    const liveCount = Math.min(rawChars, Math.max(1, Math.ceil(progress * rawChars)));
    context.setSession({
      sampleId: sample.id,
      phase: "listening",
      isHolding: true,
      liveCount,
      finalCount: 0,
    });
  }, TIMINGS.liveTickMs);
  context.intervalsRef.current.push(intervalId);
}

function finishShortHold(context: HoldContext, sample: DictationSample, runId: number): void {
  context.setSession({
    sampleId: sample.id,
    phase: "no-speech",
    isHolding: false,
    liveCount: 0,
    finalCount: 0,
  });
  const timeoutId = window.setTimeout(() => {
    if (context.runIdRef.current === runId) {
      context.setSession({
        sampleId: sample.id,
        phase: "idle",
        isHolding: false,
        liveCount: 0,
        finalCount: 0,
      });
    }
  }, TIMINGS.noSpeechHoldMs);
  context.timeoutsRef.current.push(timeoutId);
}

export function releaseHold(context: HoldContext, sample: DictationSample): void {
  if (!context.isHoldingRef.current) {
    return;
  }
  const heldFor = performance.now() - context.holdStartRef.current;
  const runId = context.runIdRef.current;
  context.isHoldingRef.current = false;
  clearHoldAsync(context);
  if (heldFor < TIMINGS.holdThresholdMs) {
    finishShortHold(context, sample, runId);
    return;
  }
  const rawCount = countChars(sample.raw);
  const releasedAt = performance.now();
  const intervalId = window.setInterval(() => {
    if (context.runIdRef.current !== runId) {
      window.clearInterval(intervalId);
      return;
    }
    const next = getReleaseState(performance.now() - releasedAt, sample);
    context.setSession({
      sampleId: sample.id,
      phase: next.phase,
      isHolding: false,
      liveCount: rawCount,
      finalCount: next.finalCount,
    });
    if (next.phase === "idle") {
      window.clearInterval(intervalId);
    }
  }, TIMINGS.liveTickMs);
  context.intervalsRef.current.push(intervalId);
}
