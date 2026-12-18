import { motion } from "motion/react";
import { useEffect, useState } from "react";
import type { ReactElement } from "react";

import {
  BENTO_KEY_PRESETS,
  BENTO_KEYS_HOLD_MS,
  BENTO_KEYS_IDLE_MS,
  BENTO_KEYS_RELEASE_MS,
} from "@/constants/bento";
import { usePrefersReducedMotion } from "@/hooks";

const PRESET_PILL_SPRING = {
  type: "spring",
  duration: 0.35,
  bounce: 0,
} as const;

const KEY_PHASE_COUNT = 3;

function getKeyDelayMs(phase: number): number {
  if (phase === 0) {
    return BENTO_KEYS_IDLE_MS;
  }
  if (phase === 1) {
    return BENTO_KEYS_HOLD_MS;
  }
  return BENTO_KEYS_RELEASE_MS;
}

function getKeyStatusLabel(isPressed: boolean, phase: number): string {
  if (isPressed) {
    return "Listening";
  }
  if (phase === 2) {
    return "Pasted";
  }
  return "Ready";
}

export function BentoKeysTile({ isInView }: { isInView: boolean }): ReactElement {
  const isReducedMotion = usePrefersReducedMotion();
  const [presetIndex, setPresetIndex] = useState<number>(0);
  const [phase, setPhase] = useState<number>(1);
  const [isUserHeld, setIsUserHeld] = useState<boolean>(false);

  useEffect(() => {
    if (!isInView || isReducedMotion || isUserHeld) {
      return undefined;
    }

    const delayMs = getKeyDelayMs(phase);
    const timer = window.setTimeout(() => {
      if (phase + 1 >= KEY_PHASE_COUNT) {
        setPhase(0);
        setPresetIndex((prev) => (prev + 1) % BENTO_KEY_PRESETS.length);
      } else {
        setPhase((prev) => prev + 1);
      }
    }, delayMs);

    return () => {
      window.clearTimeout(timer);
    };
  }, [isInView, isReducedMotion, isUserHeld, phase]);

  const activePreset = BENTO_KEY_PRESETS[presetIndex] ?? BENTO_KEY_PRESETS[0];
  if (!activePreset) {
    return <article className="ld-bento-tile ld-bento-mint" />;
  }

  const isPressed = isUserHeld || (!isReducedMotion && phase === 1);
  const statusLabel = getKeyStatusLabel(isPressed, phase);

  return (
    <article className="ld-bento-tile ld-bento-mint">
      <div className="ld-bento-copy">
        <h3>
          <strong>Hold a key, start talking.</strong> Press the keys below or pick a preset to test
          your shortcut.
        </h3>
      </div>

      <div className="ld-bento-keys-panel">
        <div className="ld-bento-preset-row">
          <div className="ld-bento-preset-tabs" role="tablist" aria-label="Shortcut presets">
            {BENTO_KEY_PRESETS.map((preset, itemIndex) => {
              const isSelected = itemIndex === presetIndex;
              return (
                <button
                  key={preset.label}
                  type="button"
                  role="tab"
                  aria-selected={isSelected}
                  onClick={() => {
                    setPresetIndex(itemIndex);
                    setPhase(1);
                  }}
                >
                  {isSelected ? (
                    <motion.span
                      layoutId="bento-key-preset-pill"
                      transition={PRESET_PILL_SPRING}
                      className="ld-bento-preset-bg"
                      aria-hidden="true"
                    />
                  ) : null}
                  <span className="relative z-10">{preset.label}</span>
                </button>
              );
            })}
          </div>
          <span className={`ld-bento-keystatus ${isPressed ? "on" : ""}`}>{statusLabel}</span>
        </div>

        <button
          type="button"
          className={`ld-bento-keystage ${isPressed ? "down" : ""}`}
          aria-label={`Test ${activePreset.keys.join(" plus ")} shortcut`}
          onPointerDown={() => {
            setIsUserHeld(true);
          }}
          onPointerUp={() => {
            setIsUserHeld(false);
            setPhase(2);
          }}
          onPointerCancel={() => {
            setIsUserHeld(false);
          }}
          onPointerLeave={() => {
            if (isUserHeld) {
              setIsUserHeld(false);
            }
          }}
        >
          {activePreset.keys.map((keyLabel) => (
            <kbd key={`${activePreset.label}-${keyLabel}`}>{keyLabel}</kbd>
          ))}
        </button>
      </div>
    </article>
  );
}
