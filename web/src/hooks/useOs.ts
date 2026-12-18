import { useEffect, useState } from "react";

import { OS_NAMES } from "@/constants/sections";
import type { OsId, UseOsResult } from "@/types";

const OS_EVENT_NAME = "bakbak:os";

function detectOs(): OsId {
  if (typeof navigator === "undefined") {
    return "linux";
  }
  const ua = navigator.userAgent.toLowerCase();
  if (ua.includes("android") || ua.includes("iphone") || ua.includes("ipad")) {
    return "phone";
  }
  if (ua.includes("win")) {
    return "windows";
  }
  if (ua.includes("mac")) {
    return "mac";
  }
  if (ua.includes("linux") || ua.includes("x11")) {
    return "linux";
  }
  return "other";
}

function setPreviewOs(nextOs: OsId | null): void {
  window.dispatchEvent(new CustomEvent(OS_EVENT_NAME, { detail: nextOs }));
}

export function useOS(): UseOsResult {
  const [os, setOs] = useState<OsId>(detectOs);

  useEffect(() => {
    const onCustomOs = (event: Event): void => {
      if (!(event instanceof CustomEvent)) {
        return;
      }
      const detail: unknown = event.detail;
      if (detail === null) {
        setOs(detectOs());
        return;
      }
      if (
        detail === "linux" ||
        detail === "windows" ||
        detail === "mac" ||
        detail === "phone" ||
        detail === "other"
      ) {
        setOs(detail);
      }
    };

    window.addEventListener(OS_EVENT_NAME, onCustomOs);
    return () => {
      window.removeEventListener(OS_EVENT_NAME, onCustomOs);
    };
  }, []);

  return {
    os,
    name: OS_NAMES[os],
    isSupported: os === "linux",
    setPreviewOs,
  };
}
