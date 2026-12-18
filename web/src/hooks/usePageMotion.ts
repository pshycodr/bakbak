import { gsap } from "gsap";
import { ScrollTrigger } from "gsap/ScrollTrigger";
import { useEffect } from "react";

import { usePrefersReducedMotion } from "@/hooks/usePrefersReducedMotion";

gsap.registerPlugin(ScrollTrigger);

const PARALLAX_Y_OFFSET = -26;
const ROW_START_SCALE = 0.94;
const ROW_START_Y = 70;
const ROW_START_OPACITY = 0.25;
const ROW_SCRUB = 0.5;
const VIS_START_Y = 40;
const VIS_END_Y = -24;
const BADGE_START_SCALE = 0.82;
const BADGE_DURATION = 0.45;
const HEADING_START_Y = 32;
const HEADING_DURATION = 0.7;

function registerHowRowMotion(row: HTMLElement): void {
  gsap.fromTo(
    row,
    { scale: ROW_START_SCALE, y: ROW_START_Y, opacity: ROW_START_OPACITY },
    {
      scale: 1,
      y: 0,
      opacity: 1,
      ease: "none",
      scrollTrigger: { trigger: row, start: "top 98%", end: "top 58%", scrub: ROW_SCRUB },
    },
  );

  const visual = row.querySelector<HTMLElement>(".ld-vis");
  if (visual) {
    gsap.fromTo(
      visual,
      { y: VIS_START_Y },
      {
        y: VIS_END_Y,
        ease: "none",
        scrollTrigger: { trigger: row, start: "top bottom", end: "bottom top", scrub: true },
      },
    );
  }

  const badge = row.querySelector<HTMLElement>(".n");
  if (badge) {
    gsap.from(badge, {
      scale: BADGE_START_SCALE,
      opacity: 0,
      duration: BADGE_DURATION,
      ease: "expo.out",
      immediateRender: false,
      clearProps: "transform",
      scrollTrigger: { trigger: row, start: "top 72%", once: true },
    });
  }
}

function registerHowScrollMotion(): void {
  const headingNodes = gsap.utils.toArray<HTMLElement>("#how .ld-h2, #how .ld-lede");
  for (const heading of headingNodes) {
    gsap.from(heading, {
      y: HEADING_START_Y,
      opacity: 0,
      duration: HEADING_DURATION,
      ease: "expo.out",
      immediateRender: false,
      clearProps: "transform",
      scrollTrigger: { trigger: heading, start: "top 88%", once: true },
    });
  }

  const rows = gsap.utils.toArray<HTMLElement>("#how .ld-how-row");
  for (const row of rows) {
    registerHowRowMotion(row);
  }
}

function registerHeroParallax(): void {
  const heroElement = document.querySelector<HTMLElement>("[data-hero-parallax]");
  if (!heroElement) {
    return;
  }
  gsap.to(heroElement, {
    y: PARALLAX_Y_OFFSET,
    ease: "none",
    scrollTrigger: { trigger: heroElement, start: "top top", end: "bottom top", scrub: true },
  });
}

export function usePageMotion(): void {
  const prefersReducedMotion = usePrefersReducedMotion();

  useEffect(() => {
    if (prefersReducedMotion) {
      return undefined;
    }

    const ctx = gsap.context(() => {
      registerHeroParallax();
      registerHowScrollMotion();
    });

    return () => {
      ctx.revert();
    };
  }, [prefersReducedMotion]);
}
