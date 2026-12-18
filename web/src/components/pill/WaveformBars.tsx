import type { ReactElement } from "react";

import type { WaveformBarsProps } from "@/types";

const BAR_IDS = ["bar-a", "bar-b", "bar-c", "bar-d", "bar-e"];

export function WaveformBars({ isActive, tone = "mint" }: WaveformBarsProps): ReactElement {
  return (
    <span className="waveform" data-active={isActive} data-tone={tone} aria-hidden="true">
      {BAR_IDS.map((id) => (
        <span key={id} className="waveform-bar" />
      ))}
    </span>
  );
}
