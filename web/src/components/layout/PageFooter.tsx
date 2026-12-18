import { ArrowUpRight } from "lucide-react";
import type { ReactElement } from "react";

import { BrandMark } from "@/components/layout/BrandMark";
import { SITE } from "@/constants/site";

export function PageFooter(): ReactElement {
  return (
    <footer className="ld-foot2">
      <div className="ld-foot2-shell">
        <div className="ld-fcols">
          <div className="ld-fb">
            <BrandMark tone="cream" size="md" />
            <p>Offline desktop voice dictation for English, Hindi, Bengali, and eight more.</p>
            <div className="ld-foot-actions">
              <a href="#download" className="ld-foot-cta">
                Download BakBak
              </a>
              <a href={SITE.githubUrl} target="_blank" rel="noreferrer" className="ld-foot-ghost">
                <span>GitHub</span>
                <ArrowUpRight size={15} aria-hidden="true" />
              </a>
            </div>
          </div>

          <div className="ld-fcol">
            <h4>Product</h4>
            <div className="ld-flinks">
              <a href="#how">How it works</a>
              <a href="#langs">Languages</a>
              <a href="#privacy">Offline</a>
              <a href="#download">Download</a>
            </div>
          </div>

          <div className="ld-fcol">
            <h4>Resources</h4>
            <div className="ld-flinks">
              <a href="#faq">FAQ</a>
              <a href={SITE.githubUrl} target="_blank" rel="noreferrer">
                GitHub
              </a>
              <a href={SITE.releasesUrl} target="_blank" rel="noreferrer">
                Releases
              </a>
              <a href={SITE.issuesUrl} target="_blank" rel="noreferrer">
                Issues
              </a>
            </div>
          </div>

          <div className="ld-fcol">
            <h4>Open Source</h4>
            <div className="ld-flinks">
              <a href={SITE.authorUrl} target="_blank" rel="noreferrer">
                {SITE.authorLabel}
              </a>
              <a href={`mailto:${SITE.contactEmail}`}>{SITE.contactEmail}</a>
              <a href={SITE.licenseUrl} target="_blank" rel="noreferrer">
                GPL-3.0 License
              </a>
              <span className="ld-foot-meta">Version {SITE.version}</span>
            </div>
          </div>
        </div>

        <div className="ld-foot-banner" aria-hidden="true">
          <span className="ld-foot-word">BakBak</span>
        </div>
      </div>
    </footer>
  );
}
