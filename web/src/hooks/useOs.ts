import { useSyncExternalStore } from "react";

import { OS_NAMES } from "@/constants/sections";
import type { OsId, UseOsResult } from "@/types";

function detectOs(): OsId {
  if (typeof navigator === "undefined") {
    return "linux";
  }
  const userAgent = navigator.userAgent.toLowerCase();
  if (userAgent.includes("android") || userAgent.includes("iphone") || userAgent.includes("ipad")) {
    return "phone";
  }
  if (userAgent.includes("win")) {
    return "windows";
  }
  if (userAgent.includes("mac")) {
    return "mac";
  }
  if (userAgent.includes("linux") || userAgent.includes("x11")) {
    return "linux";
  }
  return "other";
}

function subscribe(): () => void {
  return () => undefined;
}

function getServerSnapshot(): OsId {
  return "linux";
}

export function useOS(): UseOsResult {
  const os = useSyncExternalStore(subscribe, detectOs, getServerSnapshot);

  return {
    os,
    name: OS_NAMES[os],
    isSupported: os === "linux",
  };
}
