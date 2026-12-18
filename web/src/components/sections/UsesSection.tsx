import type { ReactElement } from "react";

import { USE_CASE_ITEMS } from "@/constants/sections";

export function UsesSection(): ReactElement {
  return (
    <section className="ld-sec ld-wrap">
      <h2 className="ld-h2">Built for everyday writing.</h2>
      <div className="ld-uses">
        {USE_CASE_ITEMS.map((item) => (
          <article key={item.id}>
            <h3>{item.title}</h3>
            <p>{item.description}</p>
          </article>
        ))}
      </div>
    </section>
  );
}
