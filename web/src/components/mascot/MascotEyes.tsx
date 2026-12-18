import type { ReactElement, RefObject } from "react";

export function MascotEyes({
  isDone,
  eyesRef,
}: {
  isDone: boolean;
  eyesRef: RefObject<SVGGElement | null>;
}): ReactElement {
  if (isDone) {
    return (
      <g fill="none" stroke="#06162A" strokeWidth="38" strokeLinecap="round">
        <path d="M362 455q40-78 84-8" />
        <path d="M522 412q40-78 84-8" />
      </g>
    );
  }
  return (
    <g ref={eyesRef}>
      <g className="look">
        <g className="blink" fill="#06162A">
          <rect x="366" y="355" width="78" height="150" rx="39" transform="rotate(-10 405 430)" />
          <rect x="525" y="315" width="78" height="150" rx="39" transform="rotate(-10 564 390)" />
        </g>
      </g>
    </g>
  );
}
