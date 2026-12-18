import { useState } from "react";
import type { ReactElement } from "react";

import { OsPreviewBar } from "@/components/sections/OsPreviewBar";
import { COMING_SOON_OS_NAMES, INSTALL_PACKAGES } from "@/constants/sections";
import { SITE } from "@/constants/site";
import { useCopy, useOS } from "@/hooks";
import type { OsId } from "@/types";

function getInstallSubtitle(isSupported: boolean, os: OsId): string {
  if (isSupported) {
    return "Available today for Linux (Wayland and X11) with Python 3.13+ and PySide6. Windows and macOS versions are in the works.";
  }
  const comingSoonName = COMING_SOON_OS_NAMES[os];
  if (comingSoonName) {
    return `${comingSoonName} support is coming soon. Today you can download and run BakBak on Linux desktops.`;
  }
  return "Available today on Linux desktops, with Windows and macOS versions planned next.";
}

export function DownloadSection(): ReactElement {
  const { os, isSupported } = useOS();
  const [tabIndex, setTabIndex] = useState<number>(0);
  const { isCopied, copy } = useCopy();

  const activeItem = INSTALL_PACKAGES[tabIndex] ?? INSTALL_PACKAGES[0];
  if (!activeItem) {
    return <section id="download" className="ld-dl" />;
  }
  const commandText = activeItem.commands ? activeItem.commands.join("\n") : "";
  const subtitle = getInstallSubtitle(isSupported, os);

  return (
    <section id="download" className="ld-dl">
      <h2 className="ld-h2">Download BakBak</h2>
      <p className="ld-lede">{subtitle}</p>

      <div>
        <OsPreviewBar />
      </div>

      <ul className="ld-road" aria-label="Platform availability">
        <li className={os === "linux" ? "shipped you" : "shipped"}>
          <b>Linux</b>
          <span>Wayland (Hyprland, GNOME, KDE) &amp; X11</span>
          <em>Available now</em>
        </li>
        <li className={os === "windows" ? "you" : ""}>
          <b>Windows</b>
          <span>Desktop shortcut &amp; clipboard paste</span>
          <em>Planned</em>
        </li>
        <li className={os === "mac" ? "you" : ""}>
          <b>macOS</b>
          <span>Desktop offline voice dictation</span>
          <em>Planned</em>
        </li>
      </ul>

      <div className="ld-tabs" role="tablist" aria-label="Linux install methods">
        {INSTALL_PACKAGES.map((item, itemIndex) => (
          <button
            key={item.id}
            type="button"
            role="tab"
            aria-selected={itemIndex === tabIndex}
            onClick={() => {
              setTabIndex(itemIndex);
            }}
          >
            {item.label}
          </button>
        ))}
      </div>

      <div className="ld-panel" role="tabpanel">
        {activeItem.commands ? (
          <div className="ld-cmd">
            <pre>
              <code>{commandText}</code>
            </pre>
            <button
              type="button"
              onClick={() => {
                copy(commandText);
              }}
            >
              {isCopied ? "Copied" : "Copy"}
            </button>
          </div>
        ) : (
          <div className="ld-cmd">
            <pre>
              <code>{SITE.githubUrl}</code>
            </pre>
            <a href={SITE.githubUrl} target="_blank" rel="noreferrer" className="ld-btn sm">
              GitHub
            </a>
          </div>
        )}
        <p>{activeItem.note}</p>
      </div>

      <details>
        <summary>Linux desktop notes (Wayland, X11 &amp; hotkey permissions)</summary>
        <p>
          Runs on Linux x86_64 across Wayland and X11. Add your user to the <code>input</code> group
          so global shortcuts listen in any app, then log out and back in. On GNOME and KDE Wayland,
          automatic paste uses <code>ydotool</code> when available or leaves text on your clipboard.
        </p>
      </details>
    </section>
  );
}
