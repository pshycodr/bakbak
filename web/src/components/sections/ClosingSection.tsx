import type { ReactElement } from "react";

import { BakBakMascot } from "@/components/mascot/BakBakMascot";

export function ClosingSection(): ReactElement {
  return (
    <section className="ld-sec ld-wrap">
      <div className="ld-closing">
        <BakBakMascot size={170} mood="done" shouldFollow />
        <h2 className="ld-h2">Speak once. Type everywhere.</h2>
        <p>Free, open source, and completely offline.</p>
        <a href="#download" className="ld-btn big">
          Download BakBak
        </a>
      </div>
    </section>
  );
}
