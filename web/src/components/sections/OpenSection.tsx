import { ArrowUpRight } from "lucide-react";
import type { ReactElement } from "react";

import { SITE } from "@/constants/site";

export function OpenSection(): ReactElement {
  return (
    <section className="ld-sec ld-wrap">
      <div className="ld-open">
        <div>
          <h2 className="ld-h2">Read every line. Own your tools.</h2>
          <p>
            BakBak is free, open source software under the GPL-3.0 license. Inspect the code,
            customize your shortcuts, or build it straight from the repository.
          </p>
          <div className="row">
            <a href={SITE.githubUrl} target="_blank" rel="noreferrer" className="ld-btn">
              <span>View on GitHub</span>
              <ArrowUpRight size={16} />
            </a>
          </div>
        </div>

        <ul>
          <li>
            <b>GPL-3.0 License</b>
            <span>Free to inspect, fork, and ship</span>
          </li>
          <li>
            <b>100% Local Processing</b>
            <span>No cloud calls, accounts, or telemetry</span>
          </li>
          <li>
            <b>Hold-to-Talk Flow</b>
            <span>Fast dictation across 11 languages</span>
          </li>
        </ul>
      </div>
    </section>
  );
}
