import { TIMINGS } from "@/constants/timings";
import type {
  AutoDictationResult,
  DictationSample,
  DictationTimeline,
  MascotMood,
  PillState,
  ReleaseState,
} from "@/types";

const PILL_LABELS: Record<PillState, string> = {
  idle: "",
  loading: "Loading",
  listening: "Listening",
  cleaning: "Cleaning",
  transcribing: "Transcribing",
  formatting: "Formatting",
  done: "Done",
  "no-speech": "No speech",
  error: "Failed",
};

export function countChars(text: string): number {
  return Array.from(text).length;
}

export function sliceChars(text: string, count: number): string {
  return Array.from(text).slice(0, Math.max(0, count)).join("");
}

export function getPillLabel(phase: PillState): string {
  return PILL_LABELS[phase];
}

export function getMoodForPhase(phase: PillState): MascotMood {
  if (phase === "listening") {
    return "listening";
  }
  if (
    phase === "cleaning" ||
    phase === "transcribing" ||
    phase === "formatting" ||
    phase === "loading"
  ) {
    return "thinking";
  }
  if (phase === "done") {
    return "done";
  }
  return "idle";
}

function clampProgress(value: number): number {
  return Math.min(1, Math.max(0, value));
}

function getTimeline(sample: DictationSample): DictationTimeline {
  const listenEnd = TIMINGS.liveTypeMs;
  const cleanEnd = listenEnd + TIMINGS.cleanMs;
  const transcribeEnd = cleanEnd + TIMINGS.transcribeMs;
  const formatEnd = transcribeEnd + (sample.isFormatted ? TIMINGS.formatMs : 0);
  const pasteDuration = Math.max(
    TIMINGS.minPasteMs,
    countChars(sample.final) * TIMINGS.pasteCharMs,
  );
  const pasteEnd = formatEnd + pasteDuration;
  const doneEnd = pasteEnd + TIMINGS.doneHoldMs;
  return { listenEnd, cleanEnd, transcribeEnd, formatEnd, pasteDuration, pasteEnd, doneEnd };
}

export function getTotalDuration(sample: DictationSample): number {
  return getTimeline(sample).doneEnd;
}

export function getCompletedResult(sample: DictationSample): AutoDictationResult {
  return { phase: "done", liveText: sample.raw, finalText: sample.final, isComplete: false };
}

export function getAutoState(elapsedMs: number, sample: DictationSample): AutoDictationResult {
  const timeline = getTimeline(sample);
  const rawChars = countChars(sample.raw);
  const finalChars = countChars(sample.final);

  if (elapsedMs < timeline.listenEnd) {
    const progress = clampProgress(elapsedMs / timeline.listenEnd);
    return {
      phase: "listening",
      liveText: sliceChars(sample.raw, Math.max(1, Math.ceil(progress * rawChars))),
      finalText: "",
      isComplete: false,
    };
  }
  if (elapsedMs < timeline.cleanEnd) {
    return { phase: "cleaning", liveText: sample.raw, finalText: "", isComplete: false };
  }
  if (elapsedMs < timeline.transcribeEnd) {
    return { phase: "transcribing", liveText: sample.raw, finalText: "", isComplete: false };
  }
  if (elapsedMs < timeline.formatEnd) {
    return { phase: "formatting", liveText: sample.raw, finalText: "", isComplete: false };
  }
  if (elapsedMs < timeline.pasteEnd) {
    const progress = clampProgress((elapsedMs - timeline.formatEnd) / timeline.pasteDuration);
    return {
      phase: "done",
      liveText: sample.raw,
      finalText: sliceChars(sample.final, Math.ceil(progress * finalChars)),
      isComplete: false,
    };
  }
  if (elapsedMs < timeline.doneEnd) {
    return { phase: "done", liveText: sample.raw, finalText: sample.final, isComplete: false };
  }
  return { phase: "idle", liveText: sample.raw, finalText: sample.final, isComplete: true };
}

export function getReleaseState(elapsedMs: number, sample: DictationSample): ReleaseState {
  const cleanEnd = TIMINGS.cleanMs;
  const transcribeEnd = cleanEnd + TIMINGS.transcribeMs;
  const formatEnd = transcribeEnd + (sample.isFormatted ? TIMINGS.formatMs : 0);
  const finalChars = countChars(sample.final);
  const pasteDuration = Math.max(TIMINGS.minPasteMs, finalChars * TIMINGS.pasteCharMs);
  const pasteEnd = formatEnd + pasteDuration;
  const doneEnd = pasteEnd + TIMINGS.doneHoldMs;

  if (elapsedMs < cleanEnd) {
    return { phase: "cleaning", finalCount: 0 };
  }
  if (elapsedMs < transcribeEnd) {
    return { phase: "transcribing", finalCount: 0 };
  }
  if (elapsedMs < formatEnd) {
    return { phase: "formatting", finalCount: 0 };
  }
  if (elapsedMs < pasteEnd) {
    const progress = clampProgress((elapsedMs - formatEnd) / pasteDuration);
    return { phase: "done", finalCount: Math.ceil(progress * finalChars) };
  }
  if (elapsedMs < doneEnd) {
    return { phase: "done", finalCount: finalChars };
  }
  return { phase: "idle", finalCount: finalChars };
}
