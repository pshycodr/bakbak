import { motion } from "motion/react";
import { useState } from "react";
import type { ReactElement } from "react";

import { BENTO_CONTROL_ROWS } from "@/constants/bento";

const THUMB_TRAVEL_PX = 20;
const THUMB_SPRING = {
  type: "spring",
  duration: 0.28,
  bounce: 0.14,
} as const;

export function BentoControlsTile(): ReactElement {
  const [enabledIds, setEnabledIds] = useState<Record<string, boolean>>({
    autostart: true,
    autopaste: true,
    "pause-media": false,
  });

  const handleToggle = (rowId: string): void => {
    setEnabledIds((prev) => ({
      ...prev,
      [rowId]: !prev[rowId],
    }));
  };

  return (
    <article className="ld-bento-tile ld-bento-card">
      <div className="ld-bento-copy">
        <h3>
          <strong>Set it up once.</strong> Launch at login, auto-paste on release, and mute playback
          while you speak.
        </h3>
      </div>

      <div className="ld-bento-controls">
        {BENTO_CONTROL_ROWS.map((row) => {
          const isOn = Boolean(enabledIds[row.id]);
          return (
            <button
              key={row.id}
              type="button"
              role="switch"
              aria-checked={isOn}
              className="ld-bento-ctrlrow"
              onClick={() => {
                handleToggle(row.id);
              }}
            >
              <div className="min-w-0">
                <strong>{row.label}</strong>
                <span>{row.detail}</span>
              </div>
              <span className={`ld-bento-sw ${isOn ? "on" : ""}`} aria-hidden="true">
                <motion.span
                  initial={false}
                  animate={{ x: isOn ? THUMB_TRAVEL_PX : 0 }}
                  transition={THUMB_SPRING}
                  className="ld-bento-sw-thumb"
                />
              </span>
            </button>
          );
        })}
      </div>
    </article>
  );
}
