import { OS_NAMES } from "@/constants/sections";
import type { OsId, UseOsResult } from "@/types";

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

export function useOS(): UseOsResult {
  const os = detectOs();

  return {
    os,
    name: OS_NAMES[os],
    isSupported: os === "linux",
  };
}
