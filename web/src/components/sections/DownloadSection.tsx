import { Check, Copy, Download } from "lucide-react";
import { motion, useReducedMotion } from "motion/react";
import { useEffect, useState, type ReactNode } from "react";

import { INPUT_GROUP_COMMAND } from "@/constants/install";
import { DISTRO_TABS, FALLBACK_RELEASE, resolveReleaseInstall } from "@/constants/releases";
import { useGitHubReleases } from "@/hooks/useGitHubReleases";
import { useOS } from "@/hooks/useOs";
import type { GitHubRelease, InstallCommandItem, ReleaseInstallView } from "@/types/sections";

const COPY_RESET_MS = 1800;
const ICON_SIZE = 14;
const TAB_SPRING = { type: "spring" as const, duration: 0.28, bounce: 0 };
const INPUT_GROUP_ITEM: InstallCommandItem = {
  id: "input-group",
  label: "Allow input access",
  command: INPUT_GROUP_COMMAND,
};

function renderReleaseBar(options: {
  releases: GitHubRelease[];
  selectedRelease: GitHubRelease;
  onSelectTag: (tag: string) => void;
}): ReactNode {
  const { releases, selectedRelease, onSelectTag } = options;
  return (
    <div className="ld-ver-bar">
      <label className="ld-ver-label" htmlFor="bakbak-release-select">
        Release
      </label>
      <select
        id="bakbak-release-select"
        className="ld-ver-select"
        value={selectedRelease.tagName}
        onChange={(event) => onSelectTag(event.target.value)}
      >
        {releases.map((rel, index) => (
          <option key={rel.tagName} value={rel.tagName}>
            {rel.tagName}
            {index === 0 ? " (Latest)" : ""}
          </option>
        ))}
      </select>
      <a
        className="ld-ver-notes"
        href={selectedRelease.htmlUrl}
        target="_blank"
        rel="noopener noreferrer"
      >
        Notes <span aria-hidden="true">↗</span>
      </a>
    </div>
  );
}

function renderDistroTabs(options: {
  activeTabId: string;
  shouldReduceMotion: boolean;
  onSelectTab: (id: string) => void;
}): ReactNode {
  const { activeTabId, shouldReduceMotion, onSelectTab } = options;
  return (
    <div className="ld-tabs" role="tablist" aria-label="Install method">
      {DISTRO_TABS.map((tab) => {
        const isSelected = tab.id === activeTabId;
        return (
          <button
            key={tab.id}
            type="button"
            role="tab"
            aria-selected={isSelected}
            className="ld-tab-btn"
            onClick={() => onSelectTab(tab.id)}
          >
            {isSelected ? (
              <motion.span
                layoutId="download-tab-pill"
                className="ld-tab-pill"
                transition={shouldReduceMotion ? { duration: 0 } : TAB_SPRING}
              />
            ) : null}
            <span className="ld-tab-label">{tab.label}</span>
          </button>
        );
      })}
    </div>
  );
}

function renderCommandRow(options: {
  item: InstallCommandItem;
  copiedId: string | null;
  onCopy: (item: InstallCommandItem) => void;
}): ReactNode {
  const { item, copiedId, onCopy } = options;
  const isRowCopied = copiedId === item.id;
  return (
    <div key={item.id} className={`ld-cmd-row${isRowCopied ? " is-copied" : ""}`}>
      <div className="ld-cmd-main">
        <span className="ld-cmd-label">{item.label}</span>
        <pre className="ld-cmd-code">
          <span className="ld-cmd-prompt" aria-hidden="true">
            $
          </span>
          <code>{item.command}</code>
        </pre>
      </div>
      <button
        type="button"
        className={`ld-copy-btn${isRowCopied ? " is-copied" : ""}`}
        aria-label={`Copy ${item.label} command`}
        onClick={() => onCopy(item)}
      >
        {isRowCopied ? (
          <Check size={ICON_SIZE} aria-hidden="true" />
        ) : (
          <Copy size={ICON_SIZE} aria-hidden="true" />
        )}
        <span>{isRowCopied ? "Copied" : "Copy"}</span>
      </button>
    </div>
  );
}

function renderInstallPanel(options: {
  panelKey: string;
  installView: ReleaseInstallView;
  copiedId: string | null;
  onCopy: (item: InstallCommandItem) => void;
}): ReactNode {
  const { panelKey, installView, copiedId, onCopy } = options;
  return (
    <div className="ld-panel" role="tabpanel">
      {installView.asset ? (
        <div key={`${panelKey}-asset`} className="ld-asset-row ld-panel-settle">
          <a
            className="ld-btn ld-btn-dark"
            href={installView.asset.downloadUrl}
            target="_blank"
            rel="noopener noreferrer"
          >
            <Download size={ICON_SIZE} aria-hidden="true" />
            <span>Download {installView.asset.name}</span>
          </a>
          {installView.checksumAsset ? (
            <a
              className="ld-asset-sha"
              href={installView.checksumAsset.downloadUrl}
              target="_blank"
              rel="noopener noreferrer"
            >
              SHA256SUMS ↗
            </a>
          ) : null}
        </div>
      ) : null}
      {installView.commandItems ? (
        <div className="ld-cmd-list">
          <div key={`${panelKey}-cmds`} className="ld-panel-settle">
            {installView.commandItems.map((item) => renderCommandRow({ item, copiedId, onCopy }))}
          </div>
        </div>
      ) : null}
      <p key={`${panelKey}-note`} className="ld-panel-note ld-panel-settle">
        {installView.note}
      </p>
    </div>
  );
}

export function DownloadSection(): ReactNode {
  const { os } = useOS();
  const { releases } = useGitHubReleases();
  const shouldReduceMotion = Boolean(useReducedMotion());
  const [selectedTag, setSelectedTag] = useState("");
  const [tabId, setTabId] = useState(() => (os === "windows" || os === "mac" ? "soon" : "arch"));
  const [copiedId, setCopiedId] = useState<string | null>(null);

  useEffect(() => {
    if (copiedId === null) return undefined;
    const timeoutId = window.setTimeout(() => setCopiedId(null), COPY_RESET_MS);
    return () => window.clearTimeout(timeoutId);
  }, [copiedId]);

  const handleCopyCommand = (item: InstallCommandItem): void => {
    void navigator.clipboard.writeText(item.command);
    setCopiedId(item.id);
  };

  const selectedRelease =
    releases.find((item) => item.tagName === selectedTag) ?? releases[0] ?? FALLBACK_RELEASE;
  const installView = resolveReleaseInstall(tabId, selectedRelease);
  const panelKey = `${selectedRelease.tagName}-${tabId}`;

  return (
    <section id="download" className="ld-dl ld-reveal">
      <h2 className="ld-h2">Download BakBak</h2>
      <p className="ld-lede">
        Available today for Linux. Windows and macOS support is on the roadmap.
      </p>

      <ul className="ld-road" aria-label="Platform roadmap">
        <li className={`shipped${os === "linux" ? " you" : ""}`}>
          <b>Linux</b>
          <span>Wayland (Hyprland, Sway, GNOME, KDE) &amp; X11</span>
          <em>Available now</em>
        </li>
        <li className={`planned${os === "windows" ? " you" : ""}`}>
          <b>Windows</b>
          <span>Windows 10 &amp; 11</span>
          <em>Planned</em>
        </li>
        <li className={`planned${os === "mac" ? " you" : ""}`}>
          <b>macOS</b>
          <span>Apple Silicon</span>
          <em>Planned</em>
        </li>
      </ul>

      <div className="ld-dl-shell">
        <div className="ld-dl-toolbar">
          {renderDistroTabs({ activeTabId: tabId, shouldReduceMotion, onSelectTab: setTabId })}
          {renderReleaseBar({ releases, selectedRelease, onSelectTag: setSelectedTag })}
        </div>
        {renderInstallPanel({
          panelKey,
          installView,
          copiedId,
          onCopy: handleCopyCommand,
        })}
      </div>

      <details>
        <summary>One-time setup so the hotkey works</summary>
        <div className="ld-cmd-list ld-setup-cmd">
          {renderCommandRow({
            item: INPUT_GROUP_ITEM,
            copiedId,
            onCopy: handleCopyCommand,
          })}
        </div>
        <p>
          Log out and back in to apply the change. Then hold <strong>Ctrl+Alt+Space</strong> in any
          app to talk. If automatic paste isn&apos;t available on your desktop, BakBak copies the
          text so you can press <strong>Ctrl+V</strong>.
        </p>
      </details>
    </section>
  );
}
