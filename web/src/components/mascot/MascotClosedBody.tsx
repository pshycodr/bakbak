import type { ReactElement } from "react";

const SHELL_GRADIENT_LAYERS = ["base", "lime", "emerald", "tip", "right", "top"] as const;

const OUTER_CLOSED_D =
  "M 438 186 C 618 186, 724 316, 724 468 C 724 532, 712 592, 684 646 C 650 710, 594 766, 526 802 C 466 832, 396 842, 336 840 C 312 839, 288 837, 268 836 C 226 834, 198 860, 152 894 C 120 918, 98 908, 102 872 C 108 814, 106 766, 72 722 C 38 678, 24 622, 24 558 C 24 358, 184 186, 438 186 Z";

const FACE_CLOSED_D =
  "M 442 186 C 618 186, 724 308, 724 468 C 724 532, 706 592, 672 642 C 632 702, 568 746, 494 760 C 476 763, 460 764, 444 764 C 262 764, 114 636, 114 468 C 114 314, 256 186, 442 186 Z";

export function MascotClosedBody({ prefixId }: { prefixId: string }): ReactElement {
  return (
    <g className="ld-mascot-shell">
      {SHELL_GRADIENT_LAYERS.map((layer) => (
        <path
          key={layer}
          className="ld-mascot-outer-path"
          d={OUTER_CLOSED_D}
          fill={`url(#${prefixId}-${layer})`}
        />
      ))}
      <path className="ld-mascot-face-path" d={FACE_CLOSED_D} fill="#FBF6EC" />
    </g>
  );
}
