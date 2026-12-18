import { useCallback, useEffect, useRef, useState } from "react";
import type { ReactElement } from "react";

import { BakBakMascot } from "@/components/mascot/BakBakMascot";
import { FloatingPill } from "@/components/pill/FloatingPill";
import { PLAYGROUND_EXAMPLES_BY_LANG, PLAYGROUND_MAX_LINES } from "@/constants/playgroundSamples";
import { SECTION_LANGUAGES } from "@/constants/sections";
import type { MascotMood, PillState } from "@/types";

const STEP_MS = 38;
const DONE_RESET_MS = 1800;

function resolvePlaygroundStates(
  isHolding: boolean,
  isDone: boolean,
): { mood: MascotMood; pillState: PillState } {
  if (isHolding) {
    return { mood: "listening", pillState: "listening" };
  }
  if (isDone) {
    return { mood: "done", pillState: "done" };
  }
  return { mood: "idle", pillState: "idle" };
}

function renderSheetContent(
  pastedLines: string[],
  isHolding: boolean,
  englishName: string,
): ReactElement {
  if (pastedLines.length > 0) {
    return (
      <>
        {pastedLines.map((line, lineIndex) => (
          <div key={line}>
            {line}
            {lineIndex === pastedLines.length - 1 && <i />}
          </div>
        ))}
      </>
    );
  }
  return (
    <span className="ph">
      {isHolding
        ? "Listening in the pill below. Release to paste here."
        : `Hold the button below to dictate in ${englishName}...`}
    </span>
  );
}

function renderLanguageChips(
  activeIndex: number,
  onSelect: (chipIndex: number) => void,
): ReactElement {
  return (
    <div className="ld-chips" role="tablist" aria-label="Sample languages">
      {SECTION_LANGUAGES.map((lang, chipIndex) => (
        <button
          key={lang.english}
          type="button"
          aria-pressed={chipIndex === activeIndex}
          onClick={() => {
            onSelect(chipIndex);
          }}
        >
          {lang.native}
        </button>
      ))}
    </div>
  );
}

export function PlaygroundSection(): ReactElement {
  const [langIndex, setLangIndex] = useState<number>(0);
  const [exampleIndex, setExampleIndex] = useState<number>(0);
  const [isHolding, setIsHolding] = useState<boolean>(false);
  const [isDone, setIsDone] = useState<boolean>(false);
  const [spokenText, setSpokenText] = useState<string>("");
  const [pastedLines, setPastedLines] = useState<string[]>([]);
  const doneTimerRef = useRef<number | null>(null);

  const currentLang = SECTION_LANGUAGES[langIndex] ?? SECTION_LANGUAGES[0];
  const englishName = currentLang ? currentLang.english : "English";
  const examples = PLAYGROUND_EXAMPLES_BY_LANG[englishName] ?? [
    currentLang ? currentLang.sentence : "",
  ];
  const sentence = examples[exampleIndex % examples.length] ?? "";

  const startHold = useCallback((): void => {
    if (doneTimerRef.current !== null) {
      window.clearTimeout(doneTimerRef.current);
      doneTimerRef.current = null;
    }
    setIsDone(false);
    setSpokenText("");
    setIsHolding(true);
  }, []);

  const endHold = useCallback((): void => {
    setIsHolding(false);
    if (spokenText.length > 0 && sentence.length > 0) {
      setPastedLines((prev) =>
        [...prev.filter((item) => item !== sentence), sentence].slice(-PLAYGROUND_MAX_LINES),
      );
      setExampleIndex((prev) => (prev + 1) % examples.length);
    }
    setSpokenText("");
    setIsDone(true);
    doneTimerRef.current = window.setTimeout(() => {
      setIsDone(false);
    }, DONE_RESET_MS);
  }, [examples.length, sentence, spokenText.length]);

  useEffect(() => {
    if (!isHolding) {
      return undefined;
    }
    const timer = window.setInterval(() => {
      setSpokenText((prev) =>
        prev.length >= sentence.length ? prev : sentence.slice(0, prev.length + 1),
      );
    }, STEP_MS);
    return () => {
      window.clearInterval(timer);
    };
  }, [isHolding, sentence]);

  useEffect(() => {
    return () => {
      if (doneTimerRef.current !== null) {
        window.clearTimeout(doneTimerRef.current);
      }
    };
  }, []);

  const { mood, pillState } = resolvePlaygroundStates(isHolding, isDone);

  return (
    <section className="ld-sec ld-wrap">
      <h2 className="ld-h2">Try holding the key right here.</h2>
      <p className="ld-lede">
        Pick a language below, then press and hold to watch BakBak listen and paste across examples.
      </p>

      <div className="ld-try">
        {renderLanguageChips(langIndex, (chipIndex) => {
          setLangIndex(chipIndex);
          setExampleIndex(0);
          setSpokenText("");
          setPastedLines([]);
          setIsDone(false);
        })}

        <div className="ld-peek">
          <BakBakMascot size={140} mood={mood} shouldFollow />
        </div>

        <div className={`ld-sheet ${isDone ? "pasted" : ""}`}>
          {renderSheetContent(pastedLines, isHolding, englishName)}
        </div>

        <div className="ld-dock">
          <FloatingPill state={pillState} transcript={isHolding ? spokenText : ""} size="sm" />
        </div>

        <div className="ld-keys">
          <kbd className="ld-kbd">Ctrl</kbd>
          <kbd className="ld-kbd">Alt</kbd>
          <button
            type="button"
            className={`ld-hold ${isHolding ? "on" : ""}`}
            onPointerDown={(event) => {
              event.currentTarget.setPointerCapture(event.pointerId);
              startHold();
            }}
            onPointerUp={() => {
              if (isHolding) {
                endHold();
              }
            }}
            onPointerCancel={() => {
              if (isHolding) {
                endHold();
              }
            }}
          >
            {isHolding ? "Listening... release to paste" : "Hold to talk"}
          </button>
        </div>

        <small>
          Simulated preview in {englishName} ({examples.length} examples, hold repeatedly to cycle).
        </small>
      </div>
    </section>
  );
}
