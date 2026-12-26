import type {
  GitHubRelease,
  InstallCommandItem,
  ReleaseAsset,
  ReleaseInstallView,
} from "@/types/sections";

export const GITHUB_RELEASES_API_URL = "https://api.github.com/repos/pshycodr/bakbak/releases";
export const GITHUB_RELEASES_PAGE_URL = "https://github.com/pshycodr/bakbak/releases";

export const DISTRO_TABS: readonly { id: string; label: string }[] = [
  { id: "arch", label: "Arch" },
  { id: "deb", label: "Ubuntu / Debian" },
  { id: "rpm", label: "Fedora" },
  { id: "appimage", label: "AppImage" },
  { id: "tar", label: "Tarball" },
  { id: "nix", label: "NixOS" },
  { id: "soon", label: "Windows / macOS" },
];

export const FALLBACK_RELEASE: GitHubRelease = {
  tagName: "v1.1.0",
  version: "1.1.0",
  name: "v1.1.0",
  htmlUrl: `${GITHUB_RELEASES_PAGE_URL}/tag/v1.1.0`,
  publishedAt: "",
  assets: [
    {
      name: "bakbak_1.1.0_amd64.deb",
      downloadUrl: `${GITHUB_RELEASES_PAGE_URL}/download/v1.1.0/bakbak_1.1.0_amd64.deb`,
      sizeBytes: 0,
    },
    {
      name: "bakbak-1.1.0-1.x86_64.rpm",
      downloadUrl: `${GITHUB_RELEASES_PAGE_URL}/download/v1.1.0/bakbak-1.1.0-1.x86_64.rpm`,
      sizeBytes: 0,
    },
    {
      name: "BakBak-1.1.0-x86_64.AppImage",
      downloadUrl: `${GITHUB_RELEASES_PAGE_URL}/download/v1.1.0/BakBak-1.1.0-x86_64.AppImage`,
      sizeBytes: 0,
    },
    {
      name: "bakbak-1.1.0-linux-x86_64.tar.gz",
      downloadUrl: `${GITHUB_RELEASES_PAGE_URL}/download/v1.1.0/bakbak-1.1.0-linux-x86_64.tar.gz`,
      sizeBytes: 0,
    },
    {
      name: "SHA256SUMS",
      downloadUrl: `${GITHUB_RELEASES_PAGE_URL}/download/v1.1.0/SHA256SUMS`,
      sizeBytes: 0,
    },
  ],
};

function findAsset(release: GitHubRelease, suffix: string): ReleaseAsset | null {
  return (
    release.assets.find((item) => item.name.toLowerCase().endsWith(suffix.toLowerCase())) ?? null
  );
}

function findChecksumAsset(release: GitHubRelease): ReleaseAsset | null {
  return release.assets.find((item) => item.name.toUpperCase().includes("SHA256")) ?? null;
}

const ARCH_ITEMS: InstallCommandItem[] = [
  { id: "arch-bin", label: "Prebuilt (fastest)", command: "yay -S bakbak-bin" },
  { id: "arch-src", label: "Release build", command: "yay -S bakbak" },
  { id: "arch-git", label: "Latest main", command: "yay -S bakbak-git" },
];

const NIX_ITEMS: InstallCommandItem[] = [
  { id: "nix-run", label: "Run directly", command: "nix run github:pshycodr/bakbak" },
];

function resolveDebInstall(
  release: GitHubRelease,
  checksumAsset: ReleaseAsset | null,
): ReleaseInstallView {
  const asset = findAsset(release, ".deb");
  const file = asset?.name ?? `bakbak_${release.version}_amd64.deb`;
  return {
    asset,
    checksumAsset,
    commandItems: [
      { id: "deb-install", label: "Install package", command: `sudo apt install ./${file}` },
      { id: "deb-run", label: "Launch BakBak", command: "bakbak" },
    ],
    note: `Ubuntu 22.04+, Debian 12+, Pop!_OS, and Linux Mint · ${release.tagName}.`,
  };
}

function resolveRpmInstall(
  release: GitHubRelease,
  checksumAsset: ReleaseAsset | null,
): ReleaseInstallView {
  const asset = findAsset(release, ".rpm");
  const file = asset?.name ?? `bakbak-${release.version}-1.x86_64.rpm`;
  return {
    asset,
    checksumAsset,
    commandItems: [
      { id: "rpm-install", label: "Install package", command: `sudo dnf install ./${file}` },
      { id: "rpm-run", label: "Launch BakBak", command: "bakbak" },
    ],
    note: `Fedora 39+ and RHEL-compatible distributions · ${release.tagName}.`,
  };
}

function resolveAppImageInstall(
  release: GitHubRelease,
  checksumAsset: ReleaseAsset | null,
): ReleaseInstallView {
  const asset = findAsset(release, ".AppImage");
  const file = asset?.name ?? `BakBak-${release.version}-x86_64.AppImage`;
  return {
    asset,
    checksumAsset,
    commandItems: [
      { id: "appimage-chmod", label: "Make executable", command: `chmod +x ${file}` },
      { id: "appimage-run", label: "Run BakBak", command: `./${file}` },
    ],
    note: `Single-file Linux binary for ${release.tagName}, no root install needed.`,
  };
}

function resolveTarInstall(
  release: GitHubRelease,
  checksumAsset: ReleaseAsset | null,
): ReleaseInstallView {
  const asset = findAsset(release, ".tar.gz");
  const file = asset?.name ?? `bakbak-${release.version}-linux-x86_64.tar.gz`;
  return {
    asset,
    checksumAsset,
    commandItems: [
      { id: "tar-extract", label: "Extract archive", command: `tar -xzf ${file}` },
      { id: "tar-run", label: "Run binary", command: "./bakbak/bakbak" },
    ],
    note: `Portable archive for ${release.tagName} with desktop entry and tray icon.`,
  };
}

export function resolveReleaseInstall(tabId: string, release: GitHubRelease): ReleaseInstallView {
  const checksumAsset = findChecksumAsset(release);
  const resolvers: Record<string, () => ReleaseInstallView> = {
    arch: () => ({
      asset: null,
      checksumAsset,
      commandItems: ARCH_ITEMS,
      note: "Three AUR packages: bakbak-bin (prebuilt), bakbak (release source), or bakbak-git (main branch).",
    }),
    deb: () => resolveDebInstall(release, checksumAsset),
    rpm: () => resolveRpmInstall(release, checksumAsset),
    appimage: () => resolveAppImageInstall(release, checksumAsset),
    tar: () => resolveTarInstall(release, checksumAsset),
    nix: () => ({
      asset: null,
      checksumAsset,
      commandItems: NIX_ITEMS,
      note: "Flake-enabled NixOS or standalone Nix.",
    }),
  };

  const resolver = resolvers[tabId];
  if (resolver) return resolver();

  return {
    asset: null,
    checksumAsset: null,
    commandItems: null,
    note: "Windows and macOS support is planned. Follow release updates on GitHub.",
  };
}
