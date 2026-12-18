import { useEffect, useState } from "react";

import { GUIDE_THRESHOLDS, MASCOT_GUIDE_STOPS } from "@/constants/guide";
import type { GuideStop } from "@/types";

export function useActiveGuideStop(): GuideStop {
  const [activeStop, setActiveStop] = useState<GuideStop>(
    MASCOT_GUIDE_STOPS[0] ?? {
      sectionId: "top",
      mood: "done",
      eyebrow: "Welcome",
      message: "Pick any language below to watch BakBak type it offline.",
    },
  );

  useEffect(() => {
    const elements = MASCOT_GUIDE_STOPS.map((stop) =>
      document.getElementById(stop.sectionId),
    ).filter((element): element is HTMLElement => element !== null);
    if (elements.length === 0) {
      return () => undefined;
    }

    const observer = new IntersectionObserver(
      (entries) => {
        const visible = entries
          .filter((entry) => entry.isIntersecting)
          .toSorted((first, second) => second.intersectionRatio - first.intersectionRatio);
        const topEntry = visible[0];
        if (!topEntry) {
          return;
        }
        const matched = MASCOT_GUIDE_STOPS.find((stop) => stop.sectionId === topEntry.target.id);
        if (matched) {
          setActiveStop(matched);
        }
      },
      { rootMargin: "-20% 0px -45% 0px", threshold: GUIDE_THRESHOLDS },
    );

    elements.forEach((element) => observer.observe(element));
    return () => {
      observer.disconnect();
    };
  }, []);

  return activeStop;
}
