import type { LucideIcon } from "lucide-react";

export type LanguageId =
  | "english"
  | "hindi"
  | "bengali"
  | "assamese"
  | "gujarati"
  | "kannada"
  | "malayalam"
  | "marathi"
  | "punjabi"
  | "tamil"
  | "telugu";

export type DemoScriptId = LanguageId | "mixed";

export interface GuideStop {
  sectionId: string;
  mood: "idle" | "listening" | "thinking" | "done";
  eyebrow: string;
  message: string;
}

export type ModelRoute = "whisper" | "hima" | "none";

export type ScriptFont =
  | "latin"
  | "devanagari"
  | "bangla"
  | "tamil"
  | "telugu"
  | "gujarati"
  | "kannada"
  | "malayalam"
  | "gurmukhi";

export interface DictationSample {
  id: DemoScriptId;
  label: string;
  englishName: string;
  wordmark: string;
  font: ScriptFont;
  raw: string;
  final: string;
  route: ModelRoute;
  routeLabel: string;
  isFormatted: boolean;
}

export interface SectionHeadings {
  howItWorks: HeadingContent;
  languages: HeadingContent;
  offline: HeadingContent;
  features: HeadingContent;
  places: HeadingContent;
  install: HeadingContent;
  platform: HeadingContent;
  faq: HeadingContent;
}

export interface HeadingContent {
  eyebrow: string;
  title: string;
  description: string;
}

export interface FeatureItem {
  id: string;
  title: string;
  description: string;
  icon: LucideIcon;
}

export interface StepItem {
  id: string;
  number: string;
  title: string;
  description: string;
}

export interface UseCaseItem {
  id: string;
  title: string;
  description: string;
  example: string;
  icon: LucideIcon;
  sampleId: DemoScriptId;
}

export interface InstallTab {
  id: string;
  label: string;
  command: string;
  note: string;
}

export interface ModelRow {
  id: string;
  name: string;
  purpose: string;
  size: string;
  isExperimental?: boolean;
}

export interface DesktopRow {
  id: string;
  session: string;
  hotkey: string;
  copy: string;
  paste: string;
  status: string;
}

export interface FaqItem {
  id: string;
  question: string;
  answer: string;
}

export interface RequirementItem {
  id: string;
  label: string;
  value: string;
  detail: string;
}

export interface CliCommand {
  id: string;
  command: string;
  description: string;
}

export interface FactItem {
  id: string;
  value: string;
  label: string;
}

export interface VariationCard {
  id: string;
  path: string;
  letter: string;
  name: string;
  kicker: string;
  title: string;
  description: string;
  highlights: string[];
}

export interface RouteCardData {
  id: string;
  language: string;
  scriptClass: string;
  model: string;
  size: string;
  detail: string;
  isPrimary: boolean;
}
