import type { ReactNode } from "react";

import type {
  VariationCard as VariationCardData,
  DemoScriptId,
  DesktopRow,
  DictationSample,
  FactItem,
  FaqItem,
  HeadingContent,
  InstallTab,
  ScriptFont,
} from "@/types/content";
import type { ContextApp, MascotMood, PillState, SectionTone } from "@/types/demo";

export type ButtonVariant = "primary" | "ink" | "quiet" | "light" | "outline";
export type ButtonSize = "md" | "lg";

export interface ButtonLinkProps {
  href: string;
  children: ReactNode;
  variant?: ButtonVariant;
  size?: ButtonSize;
  className?: string;
  isExternal?: boolean;
  icon?: ReactNode;
}

export interface BrandMarkProps {
  tone?: "ink" | "cream";
  size?: "sm" | "md" | "lg";
  label?: string;
  fontClass?: string;
  className?: string;
}

export interface MascotProps {
  mood?: MascotMood;
  size?: "sm" | "md" | "lg" | "xl";
  className?: string;
  alt?: string;
}

export interface FloatingPillProps {
  state: PillState;
  transcript?: string;
  transcriptFontClass?: string;
  label?: string;
  isVisible?: boolean;
  size?: "md" | "sm";
  className?: string;
}

export interface WaveformBarsProps {
  isActive: boolean;
  tone?: "light" | "dark" | "mint";
}

export interface ScriptTextProps {
  font: ScriptFont;
  children: ReactNode;
  className?: string;
}

export interface SiteHeaderProps {
  tone?: "cream" | "green" | "clear";
  variationId?: string;
  links: Array<{ label: string; href: string }>;
  brandLabel?: string;
  brandFontClass?: string;
}

export interface SiteFooterProps {
  tone?: "cream" | "ink" | "green";
  variationId?: string;
}

export interface CopyButtonProps {
  text: string;
  label?: string;
  tone?: "light" | "dark";
}

export interface SectionHeadingProps {
  content: HeadingContent;
  tone?: "light" | "dark";
  align?: "left" | "center";
  className?: string;
}

export interface BadgeProps {
  children: ReactNode;
  tone?: "mint" | "ink" | "outline" | "cream" | "sand";
  className?: string;
}

export interface HeroActionsProps {
  align?: "left" | "center";
}

export interface HoldToTalkCardProps {
  sample: DictationSample;
  phase: PillState;
  liveText: string;
  finalText: string;
}

export interface HeroSectionProps {
  selectedId: DemoScriptId;
  runKey: number;
  onSelect: (id: DemoScriptId) => void;
  onReplay: () => void;
}

export interface HowItWorksSectionProps {
  tone: SectionTone;
  heading: HeadingContent;
}

export interface LanguagesShowcaseProps {
  tone: SectionTone;
  heading: HeadingContent;
}

export interface OfflineSectionProps {
  tone: SectionTone;
  heading: HeadingContent;
}

export interface SettingsFeaturesSectionProps {
  tone: SectionTone;
  heading: HeadingContent;
}

export interface UseCasesSectionProps {
  tone: SectionTone;
  heading: HeadingContent;
}

export interface InstallSectionProps {
  tone: SectionTone;
  heading: HeadingContent;
}

export interface PlatformSectionProps {
  tone: SectionTone;
  heading: HeadingContent;
}

export interface FaqSectionProps {
  tone: SectionTone;
  heading: HeadingContent;
  items: FaqItem[];
}

export interface CallToActionProps {
  tone: "ink" | "green" | "cream";
  eyebrow: string;
  title: string;
  description: string;
  primaryLabel: string;
  secondaryLabel: string;
}

export interface InstallTabsProps {
  tabs: InstallTab[];
  tone: "light" | "dark";
}

export interface DesktopTableProps {
  rows: DesktopRow[];
}

export interface FactStripProps {
  items: FactItem[];
  tone: "cream" | "ink" | "green";
}

export interface HoldToTalkDemoProps {
  className?: string;
}

export interface LanguagePreviewProps {
  selectedId: DemoScriptId;
  runKey: number;
  onSelect: (id: DemoScriptId) => void;
  onReplay?: () => void;
  className?: string;
}

export interface AnyWindowDemoProps {
  className?: string;
}

export interface ContextWindowProps {
  app: ContextApp;
  phase: PillState;
  liveText: string;
  finalText: string;
  sampleId?: DemoScriptId;
  font?: DictationSample["font"];
}

export interface VariationPickerProps {
  className?: string;
}

export interface PillStatesDemoProps {
  className?: string;
}

export interface RoutingSectionProps {
  className?: string;
}

export interface FaqListProps {
  items: FaqItem[];
}

export interface SiteNavProps {
  tone: "cream" | "green" | "clear";
  links: Array<{ label: string; href: string }>;
}

export interface VariationCardProps {
  card: VariationCardData;
}
