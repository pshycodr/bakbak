import { useState } from "react";
import type { ReactElement } from "react";

import { FloatingPill } from "@/components/pill/FloatingPill";

const WIFI_EVENT_NAME = "bakbak:wifi";

export function PrivacySection(): ReactElement {
  const [isOffline, setIsOffline] = useState<boolean>(false);

  const toggleWifi = (): void => {
    const isNextOffline = !isOffline;
    setIsOffline(isNextOffline);
    window.dispatchEvent(new CustomEvent(WIFI_EVENT_NAME, { detail: isNextOffline }));
  };

  return (
    <section id="privacy" className="ld-sec ld-wrap ld-priv">
      <div>
        <h2 className="big">
          Works with Wi-Fi{" "}
          <button
            type="button"
            className={`ld-tg ${isOffline ? "off" : ""}`}
            aria-pressed={isOffline}
            aria-label="Toggle simulated Wi-Fi connection"
            onClick={toggleWifi}
          >
            <i />
            <span>{isOffline ? "OFF" : "ON"}</span>
          </button>
          <em className={`ld-try-it ${isOffline ? "is-hidden" : ""}`} aria-hidden={isOffline}>
            try me
          </em>
        </h2>

        <div className="ld-privp">
          <p className={`ld-priv-copy ${isOffline ? "is-hidden" : ""}`} aria-hidden={isOffline}>
            Your voice is processed locally on your own CPU or GPU. No cloud API keys, no telemetry,
            no audio recordings leaving your desk.
          </p>
          <p
            className={`ld-priv-copy still ${isOffline ? "" : "is-hidden"}`}
            aria-hidden={!isOffline}
          >
            Disconnected. Still listening, still transcribing, still pasting. Zero network calls.
          </p>
        </div>
      </div>

      <div className={`ld-laptop ${isOffline ? "off" : ""}`}>
        <span className="ld-net-tag">
          {isOffline ? "Airplane mode: active" : "Network: optional"}
        </span>
        <div className="box">
          <FloatingPill state="listening" size="sm" />
          <p className="text-sm font-semibold text-ink/75">
            {isOffline
              ? "Local speech engine active without internet"
              : "Turn Wi-Fi off to test offline dictation"}
          </p>
        </div>
      </div>
    </section>
  );
}
