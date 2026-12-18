import { Check, Globe, SlidersHorizontal } from "lucide-react";
import type { ReactElement } from "react";

import { SECTION_LANGUAGES } from "@/constants/sections";
import { SETTINGS_TOUR_SCENES } from "@/constants/settingsTour";
import { useCycle, useInView } from "@/hooks";

const SETTINGS_CYCLE_MS = 2200;
const SETTINGS_CHIP_COUNT = 6;

export function SettingsTourSection(): ReactElement {
  const { ref, isInView } = useInView();
  const sceneIndex = useCycle(SETTINGS_TOUR_SCENES.length, SETTINGS_CYCLE_MS, isInView);
  const scene = SETTINGS_TOUR_SCENES[sceneIndex] ?? SETTINGS_TOUR_SCENES[0];
  if (!scene) {
    return <section className="ld-sec ld-wrap ld-showcase" ref={ref} />;
  }

  return (
    <section className="ld-sec ld-wrap ld-showcase" ref={ref}>
      <h2 className="ld-h2">Clean controls, zero clutter.</h2>
      <p>Pick the languages you speak, bind your preferred key, and turn on auto-paste.</p>

      <div className="ld-window-frame">
        <div className="ld-window-bar">
          <div className="ld-window-dots" aria-hidden="true">
            <span />
            <span />
            <span />
          </div>
          <span className="text-xs font-semibold text-ink/60">BakBak Settings</span>
          <span className="text-xs font-semibold text-ink/50">{scene.page}</span>
        </div>

        <div className="ld-st">
          <aside>
            <div className="ld-st-brand">
              <b>BakBak</b>
            </div>
            <div data-target="languages" className={scene.page === "Languages" ? "on" : ""}>
              <Globe size={16} />
              <span>Languages</span>
            </div>
            <div data-target="general" className={scene.page === "General" ? "on" : ""}>
              <SlidersHorizontal size={16} />
              <span>General</span>
            </div>
          </aside>

          <main key={scene.page}>
            {scene.page === "Languages" ? (
              <>
                <h4>Spoken Languages</h4>
                <div className="ld-st-langs">
                  {SECTION_LANGUAGES.slice(0, SETTINGS_CHIP_COUNT).map((lang) => {
                    const isEnabled = lang.english !== "Tamil" || scene.isTamilOn;
                    return (
                      <div key={lang.english} className={isEnabled ? "on" : ""}>
                        <i>{isEnabled && <Check size={13} color="#06162A" strokeWidth={3} />}</i>
                        <span>{lang.native}</span>
                      </div>
                    );
                  })}
                </div>
                <div className="ld-st-flow">
                  <span>Auto-detect active speech</span>
                  <span>Mixed-script ready</span>
                </div>
              </>
            ) : (
              <>
                <h4>General</h4>
                <div className="ld-st-row">
                  <div>
                    <strong>Hold-to-talk shortcut</strong>
                    <span>Press and hold anywhere to dictate</span>
                  </div>
                  <button type="button" className={scene.isRecording ? "rec" : ""}>
                    {scene.isRecording ? "Press keys..." : scene.shortcut}
                  </button>
                </div>

                <div className="ld-st-row">
                  <div>
                    <strong>Start at login</strong>
                    <span>Launch quietly in the background</span>
                  </div>
                  <div className={`ld-st-sw ${scene.isStartAtLogin ? "on" : ""}`} />
                </div>

                <div className="ld-st-row">
                  <div>
                    <strong>Auto-paste into active app</strong>
                    <span>Paste automatically when you release</span>
                  </div>
                  <div className={`ld-st-sw ${scene.isPasteAuto ? "on" : ""}`} />
                </div>
              </>
            )}
          </main>
        </div>
      </div>
    </section>
  );
}
