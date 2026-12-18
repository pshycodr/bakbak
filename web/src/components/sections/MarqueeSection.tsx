import type { ReactElement } from "react";

import { SECTION_LANGUAGES } from "@/constants/sections";

export function MarqueeSection(): ReactElement {
  return (
    <div className="ld-marquee" aria-hidden="true">
      <div className="ld-run r0">
        {SECTION_LANGUAGES.map((lang) => (
          <span key={`r0-a-${lang.english}`}>
            {lang.native} · {lang.english}
          </span>
        ))}
        {SECTION_LANGUAGES.map((lang) => (
          <span key={`r0-b-${lang.english}`}>
            {lang.native} · {lang.english}
          </span>
        ))}
      </div>
      <div className="ld-run r1">
        {SECTION_LANGUAGES.map((lang) => (
          <span key={`r1-a-${lang.english}`}>{lang.sentence}</span>
        ))}
        {SECTION_LANGUAGES.map((lang) => (
          <span key={`r1-b-${lang.english}`}>{lang.sentence}</span>
        ))}
      </div>
    </div>
  );
}
