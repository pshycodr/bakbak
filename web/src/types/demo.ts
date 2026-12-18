import type { LucideIcon } from "lucide-react";
import type { RefObject } from "react";

import type { DemoScriptId, DictationSample } from "@/types/content";

export type PillState =
  | "idle"
  | "loading"
  | "listening"
  | "cleaning"
  | "transcribing"
  | "formatting"
  | "done"
  | "no-speech"
  | "error";

export type MascotMood = "idle" | "listening" | "thinking" | "done";

export type SectionTone = "cream" | "white" | "sand" | "ink" | "green";

export type ContextAppId = "chat" | "editor" | "email" | "notes";

export type SettingsTabId = "general" | "languages" | "models" | "pipeline";

export type PipelinePhase =
  | "idle"
  | "listening"
  | "cleaning"
  | "transcribing"
  | "formatting"
  | "done";

export interface ContextApp {
  id: ContextAppId;
  label: string;
  sampleId: DemoScriptId;
  windowTitle: string;
  icon: LucideIcon;
  hint: string;
}

export interface LocalizedAppCopy {
  chat: {
    workspace: string;
    channel: string;
    firstAuthor: string;
    firstMessage: string;
    secondAuthor: string;
    secondMessage: string;
    placeholder: string;
  };
  editor: {
    title: string;
    badge: string;
    lead: string;
    placeholder: string;
    footer: string;
  };
  email: {
    to: string;
    subject: string;
    placeholder: string;
  };
  notes: {
    title: string;
    badge: string;
    lead: string;
    placeholder: string;
  };
}

export interface AutoDictationResult {
  phase: PillState;
  liveText: string;
  finalText: string;
  isComplete: boolean;
}

export interface CopyResult {
  isCopied: boolean;
  copy: (text: string) => void;
}

export interface ReleaseState {
  phase: PillState;
  finalCount: number;
}

export interface HoldToTalkResult {
  phase: PillState;
  liveText: string;
  finalText: string;
  isHolding: boolean;
  startHold: () => void;
  endHold: () => void;
}

export interface PillStateOption {
  id: PillState;
  label: string;
  description: string;
  isPulsing?: boolean;
}

export interface PipelineScene {
  phase: "idle" | "listening" | "cleaning" | "transcribing" | "formatting" | "done";
  isKeyDown: boolean;
  typedLive: string;
  typedFinal: string;
  stepIndex: number;
}

export interface SettingsScene {
  tab: SettingsTabId;
  isCleanupOn: boolean;
  isFormattingOn: boolean;
  isLiveTranscriptOn: boolean;
}

export interface DictationTimeline {
  listenEnd: number;
  cleanEnd: number;
  transcribeEnd: number;
  formatEnd: number;
  pasteDuration: number;
  pasteEnd: number;
  doneEnd: number;
}

export interface PipelinePillProps {
  scene: PipelineScene;
}

export interface SettingsPanelProps {
  scene: SettingsScene;
}

export interface PipelineEditorProps {
  scene: PipelineScene;
}

export interface HoldSession {
  sampleId: string;
  phase: PillState;
  isHolding: boolean;
  liveCount: number;
  finalCount: number;
}

export interface HoldContext {
  isHoldingRef: RefObject<boolean>;
  holdStartRef: RefObject<number>;
  runIdRef: RefObject<number>;
  timeoutsRef: RefObject<number[]>;
  intervalsRef: RefObject<number[]>;
  setSession: (session: HoldSession) => void;
}

export interface AutoFrame {
  key: string;
  elapsed: number;
}

export interface AutoDictationHookOptions {
  sample: DictationSample;
  runKey: number;
  isEnabled?: boolean;
}

export interface PipelineStageProps {
  className?: string;
}

export interface SettingsStageProps {
  className?: string;
}

export interface KeycapGroupProps {
  isPressed: boolean;
  tone?: "light" | "dark" | "ghost";
  size?: "sm" | "md" | "lg";
  className?: string;
}

export interface KeycapProps {
  label: string;
  isPressed: boolean;
  tone: "light" | "dark" | "ghost";
  size: "sm" | "md" | "lg";
  isWide?: boolean;
}
