import type { ReactElement } from "react";

export function MascotClosedDefs({ prefixId }: { prefixId: string }): ReactElement {
  return (
    <>
      <linearGradient
        id={`${prefixId}-base`}
        x1="120"
        y1="220"
        x2="290"
        y2="900"
        gradientUnits="userSpaceOnUse"
      >
        <stop offset="0" stopColor="#f2fceb" />
        <stop offset="0.28" stopColor="#b4faad" />
        <stop offset="0.58" stopColor="#58eb9b" />
        <stop offset="0.82" stopColor="#37cd7f" />
        <stop offset="1" stopColor="#49f3b2" />
      </linearGradient>
      <radialGradient
        id={`${prefixId}-lime`}
        cx="95"
        cy="540"
        r="300"
        gradientUnits="userSpaceOnUse"
      >
        <stop offset="0" stopColor="#96f79c" stopOpacity="0.95" />
        <stop offset="0.55" stopColor="#7ef29d" stopOpacity="0.45" />
        <stop offset="1" stopColor="#58eb9b" stopOpacity="0" />
      </radialGradient>
      <radialGradient
        id={`${prefixId}-emerald`}
        cx="215"
        cy="765"
        r="210"
        gradientUnits="userSpaceOnUse"
      >
        <stop offset="0" stopColor="#2ac77a" stopOpacity="0.92" />
        <stop offset="0.55" stopColor="#3cd78a" stopOpacity="0.48" />
        <stop offset="1" stopColor="#49f3b2" stopOpacity="0" />
      </radialGradient>
      <radialGradient
        id={`${prefixId}-tip`}
        cx="118"
        cy="895"
        r="145"
        gradientUnits="userSpaceOnUse"
      >
        <stop offset="0" stopColor="#49f7b6" stopOpacity="0.95" />
        <stop offset="0.6" stopColor="#45e9a3" stopOpacity="0.45" />
        <stop offset="1" stopColor="#37cd7f" stopOpacity="0" />
      </radialGradient>
      <radialGradient
        id={`${prefixId}-right`}
        cx="565"
        cy="795"
        r="220"
        gradientUnits="userSpaceOnUse"
      >
        <stop offset="0" stopColor="#c9fbbf" stopOpacity="0.98" />
        <stop offset="0.55" stopColor="#95f7ac" stopOpacity="0.55" />
        <stop offset="1" stopColor="#58eb9b" stopOpacity="0" />
      </radialGradient>
      <radialGradient
        id={`${prefixId}-top`}
        cx="145"
        cy="340"
        r="210"
        gradientUnits="userSpaceOnUse"
      >
        <stop offset="0" stopColor="#f6fdef" stopOpacity="0.98" />
        <stop offset="0.55" stopColor="#e2fbd9" stopOpacity="0.55" />
        <stop offset="1" stopColor="#b4faad" stopOpacity="0" />
      </radialGradient>
    </>
  );
}
