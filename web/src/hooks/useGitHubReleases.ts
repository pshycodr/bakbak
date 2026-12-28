import { useEffect, useState } from "react";

import { FALLBACK_RELEASE, GITHUB_RELEASES_API_URL } from "@/constants/releases";
import type { GitHubRelease, ReleaseAsset, UseReleasesResult } from "@/types/sections";

const RELEASE_CACHE_KEY = "bakbak:github-releases:v1";
const CACHE_TTL_MS = 300_000;

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null;
}

function pickString(record: Record<string, unknown>, key: string, fallback = ""): string {
  const value = record[key];
  return typeof value === "string" && value ? value : fallback;
}

function isReleaseAsset(value: unknown): value is ReleaseAsset {
  if (!isRecord(value)) return false;
  return (
    typeof value.name === "string" &&
    typeof value.downloadUrl === "string" &&
    typeof value.sizeBytes === "number"
  );
}

function isGitHubRelease(value: unknown): value is GitHubRelease {
  if (!isRecord(value) || !Array.isArray(value.assets)) return false;
  return (
    typeof value.tagName === "string" &&
    typeof value.version === "string" &&
    typeof value.name === "string" &&
    typeof value.htmlUrl === "string" &&
    typeof value.publishedAt === "string" &&
    value.assets.every(isReleaseAsset)
  );
}

function readCachedReleases(): GitHubRelease[] | null {
  if (typeof window === "undefined") return null;
  try {
    const raw = window.localStorage.getItem(RELEASE_CACHE_KEY);
    if (!raw) return null;
    const parsed: unknown = JSON.parse(raw);
    if (!isRecord(parsed) || typeof parsed.cachedAt !== "number") return null;
    if (Date.now() - parsed.cachedAt >= CACHE_TTL_MS) return null;
    if (!Array.isArray(parsed.releases) || parsed.releases.length === 0) return null;
    return parsed.releases.filter(isGitHubRelease);
  } catch {
    return null;
  }
}

function writeCachedReleases(releases: GitHubRelease[]): void {
  if (typeof window === "undefined") return;
  try {
    const payload = { cachedAt: Date.now(), releases };
    window.localStorage.setItem(RELEASE_CACHE_KEY, JSON.stringify(payload));
  } catch {
    // Ignore storage quota or private-mode errors
  }
}

function parseRawAsset(raw: unknown): ReleaseAsset | null {
  if (!isRecord(raw)) return null;
  const name = pickString(raw, "name");
  const url = pickString(raw, "browser_download_url");
  const sizeBytes = typeof raw.size === "number" ? raw.size : 0;
  return name && url ? { name, downloadUrl: url, sizeBytes } : null;
}

function parseRawRelease(raw: unknown): GitHubRelease | null {
  if (!isRecord(raw) || raw.draft === true || raw.prerelease === true) return null;
  const tagName = pickString(raw, "tag_name");
  const htmlUrl = pickString(raw, "html_url");
  if (!tagName || !htmlUrl) return null;

  const rawAssets = Array.isArray(raw.assets) ? raw.assets : [];
  const assets = rawAssets.map(parseRawAsset).filter((item): item is ReleaseAsset => item !== null);
  return {
    tagName,
    version: tagName.replace(/^v/, ""),
    name: pickString(raw, "name", tagName),
    htmlUrl,
    publishedAt: pickString(raw, "published_at"),
    assets,
  };
}

export function useGitHubReleases(): UseReleasesResult {
  const [releases, setReleases] = useState<GitHubRelease[]>([FALLBACK_RELEASE]);
  const [isLoading, setIsLoading] = useState(true);

  useEffect(() => {
    const controller = new AbortController();

    async function loadReleases(): Promise<void> {
      try {
        const cached = readCachedReleases();
        if (cached && cached.length > 0) {
          setReleases(cached);
          return;
        }
        const response = await fetch(GITHUB_RELEASES_API_URL, {
          headers: { Accept: "application/vnd.github+json" },
          signal: controller.signal,
        });
        if (!response.ok) return;
        const json: unknown = await response.json();
        if (!Array.isArray(json)) return;
        const parsed = json
          .map(parseRawRelease)
          .filter((item): item is GitHubRelease => item !== null);
        if (parsed.length > 0) {
          setReleases(parsed);
          writeCachedReleases(parsed);
        }
      } catch {
        // Keep fallback release on network/abort errors
      } finally {
        if (!controller.signal.aborted) setIsLoading(false);
      }
    }

    void loadReleases();
    return () => controller.abort();
  }, []);

  return { releases, isLoading };
}
