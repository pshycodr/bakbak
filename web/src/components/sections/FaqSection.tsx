import type { ReactElement } from "react";

import { FAQ_ENTRIES } from "@/constants/sections";

export function FaqSection(): ReactElement {
  return (
    <section id="faq" className="ld-sec ld-wrap ld-faq">
      <h2 className="ld-h2">Questions, answered plainly.</h2>
      <div>
        {FAQ_ENTRIES.map((item) => (
          <details key={item.question}>
            <summary>{item.question}</summary>
            <p>{item.answer}</p>
          </details>
        ))}
      </div>
    </section>
  );
}
