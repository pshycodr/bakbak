import { useState } from "react";
import type { ReactElement } from "react";

import { PageFooter } from "@/components/layout/PageFooter";
import { ScrollToTopButton } from "@/components/layout/ScrollToTopButton";
import { SiteHeader } from "@/components/layout/SiteHeader";
import { MascotIntro } from "@/components/mascot/MascotIntro";
import { ClosingSection } from "@/components/sections/ClosingSection";
import { DownloadSection } from "@/components/sections/DownloadSection";
import { FaqSection } from "@/components/sections/FaqSection";
import { FeaturesSection } from "@/components/sections/FeaturesSection";
import { HeroSection } from "@/components/sections/HeroSection";
import { HowSection } from "@/components/sections/HowSection";
import { MarqueeSection } from "@/components/sections/MarqueeSection";
import { OpenSection } from "@/components/sections/OpenSection";
import { PlaygroundSection } from "@/components/sections/PlaygroundSection";
import { PrivacySection } from "@/components/sections/PrivacySection";
import { RaceSection } from "@/components/sections/RaceSection";
import { RawCleanSection } from "@/components/sections/RawCleanSection";
import { RingSection } from "@/components/sections/RingSection";
import { SettingsTourSection } from "@/components/sections/SettingsTourSection";
import { UsesSection } from "@/components/sections/UsesSection";
import { NAV_LINKS } from "@/constants/navigation";
import { usePageMotion } from "@/hooks";
import type { DemoScriptId } from "@/types";

export function HomePage(): ReactElement {
  usePageMotion();
  const [selectedId, setSelectedId] = useState<DemoScriptId>("hindi");
  const [runKey, setRunKey] = useState(0);

  const handleSelect = (id: DemoScriptId): void => {
    setSelectedId(id);
    setRunKey((value) => value + 1);
  };

  const handleReplay = (): void => {
    setRunKey((value) => value + 1);
  };

  return (
    <div id="top" className="min-h-screen bg-cream text-ink">
      <MascotIntro />
      <div className="relative bg-green" data-hero-parallax="">
        <SiteHeader
          links={NAV_LINKS}
          tone="green"
          brandLabel="BakBak"
          brandFontClass="font-display"
        />
        <HeroSection
          selectedId={selectedId}
          runKey={runKey}
          onSelect={handleSelect}
          onReplay={handleReplay}
        />
      </div>

      <main className="ld-page">
        <MarqueeSection />
        <HowSection />
        <RawCleanSection />
        <RaceSection />
        <PlaygroundSection />
        <RingSection />
        <FeaturesSection />
        <SettingsTourSection />
        <UsesSection />
        <PrivacySection />
        <OpenSection />
        <FaqSection />
        <ClosingSection />
        <DownloadSection />
        <PageFooter />
      </main>
      <ScrollToTopButton />
    </div>
  );
}
