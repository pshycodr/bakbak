import type { RefObject } from "react";

import type { MascotMood } from "@/types/demo";

export type OsId = "linux" | "windows" | "mac" | "phone" | "other";

export interface UseOsResult {
  os: OsId;
  name: string;
  isSupported: boolean;
}

export interface ReleaseAsset {
  name: string;
  downloadUrl: string;
  sizeBytes: number;
}

export interface GitHubRelease {
  tagName: string;
  version: string;
  name: string;
  htmlUrl: string;
  publishedAt: string;
  assets: ReleaseAsset[];
}

export interface UseReleasesResult {
  releases: GitHubRelease[];
  isLoading: boolean;
}

export interface InstallCommandItem {
  id: string;
  label: string;
  command: string;
}

export interface ReleaseInstallView {
  asset: ReleaseAsset | null;
  checksumAsset: ReleaseAsset | null;
  commandItems: InstallCommandItem[] | null;
  note: string;
}

export interface UseInViewResult {
  ref: RefObject<HTMLDivElement | null>;
  isInView: boolean;
}

export interface BakBakMascotProps {
  size?: number;
  mood?: MascotMood;
  isTalking?: boolean;
  shouldFollow?: boolean;
  className?: string;
}

export interface InstallMethod {
  id: string;
  label: string;
  commands: string[] | null;
  note: string;
}

export interface StepRow {
  id: string;
  title: string;
  description: string;
}

export interface TextPair {
  id: string;
  title: string;
  description: string;
}

export interface SettingsTourScene {
  page: "Languages" | "General";
  isTamilOn: boolean;
  isRecording: boolean;
  shortcut: string;
  isStartAtLogin: boolean;
  isPasteAuto: boolean;
}

export interface BentoWindowSample {
  id: string;
  appLabel: string;
  dictated: string;
  langBadge: string;
}

export interface BentoControlRow {
  id: string;
  label: string;
  detail: string;
}
