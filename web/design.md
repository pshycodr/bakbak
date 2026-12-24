# BakBak Website Design System

Reference specification for reproducing BakBak's visual aesthetic, typography, color tokens, spacing, borders, motion, and page hierarchy across future pages.

---

## 1. Aesthetic Direction & Core Principles

- **Light-first editorial + tactile desktop craft**: Warm cream canvas (`#faf7ec`) paired with high-contrast deep navy (`#06162a`), vibrant mint/green accents (`#42d784`, `#50efa7`, `#8af857`), crisp white elevated cards (`#ffffff`), and occasional deep-navy contrast blocks (stat tile, open-source/terminal cards, footer).
- **Editorial + geometric pairing**: Friendly geometric display & body sans (`Bricolage Grotesque` + `Figtree`) balanced against italic/editorial serif highlights (`EB Garamond`) in hero headlines.
- **Tactile physicality**: Real desktop keycaps with bottom lip shadows (`box-shadow: 0 5px 0 #06162a`), live floating voice pill, subtle `2px` hairline borders, and physically responsive spring animations.
- **Interactive demos over static screenshots**: Product capabilities are shown through live animated stages (Hero switcher, Hold-to-Talk playground, Bento grid tiles, Settings tour) rather than static app screenshots.
- **Platform-neutral product narrative**: Main page copy describes the product, features, and 11-language support. OS availability, distro packages, and Wayland/X11 setup notes belong exclusively inside `#download`.

---

## 2. Color Tokens

Defined in [`src/styles/index.css`](src/styles/index.css) (`@theme`) and [`src/styles/sections.css`](src/styles/sections.css).

### Primary Surfaces & Ink

| Token                       | Hex       | Role                                                           |
| --------------------------- | --------- | -------------------------------------------------------------- |
| `--color-cream` / `--ld-bg` | `#faf7ec` | Global page background                                         |
| `--color-sand`              | `#f2eedf` | Soft tinted secondary surface                                  |
| `--color-paper`             | `#ffffff` | Elevated cards, keycaps, inputs, mock window                   |
| `--color-ink` / `--ld-fg`   | `#06162a` | Primary text, dark contrast cards, keycap borders, footer card |
| `--color-ink-soft`          | `#0e2644` | Dark card secondary surfaces (`footer` ghost button)           |
| `--color-ink-mute`          | `#1b3350` | Dark card hairline dividers and borders                        |
| `--color-muted`             | `#566175` | Secondary body copy and captions on light surfaces             |
| `--color-muted-light`       | `#8b95a6` | Subtle labels and inactive metadata                            |

### Greens, Accents & Status

| Token                            | Hex       | Role                                                                                 |
| -------------------------------- | --------- | ------------------------------------------------------------------------------------ |
| `--color-green`                  | `#42d784` | Hero section background (`bg-green`)                                                 |
| `--color-green-deep`             | `#3acc74` | Active borders (`done` field state, shipped timeline line)                           |
| `--color-mint`                   | `#50efa7` | Primary dark-surface CTA fill, selection highlight, footer headings, pill highlights |
| `--color-seafoam`                | `#7bf9b5` | Soft mint tint                                                                       |
| `--color-green-light`            | `#aff9ba` | Mint bento tile surface (`BentoKeysTile`)                                            |
| `--color-pale-mint`              | `#d7fcd9` | Pressed keystage tint, subtle mint badges                                            |
| `--color-lime`                   | `#8af857` | Depressed `<kbd>` active fill, hover highlight on dark-surface mint CTAs             |
| `--color-forest` / `--ld-accent` | `#1f8a4c` | `:focus-visible` outline, accent labels on light surfaces                            |
| `--color-forest-deep`            | `#14663a` | Deep forest text/border accent                                                       |
| `--color-coral`                  | `#ff6b6b` | Heart / warm highlight                                                               |
| `--color-error`                  | `#e5484d` | Error state                                                                          |
| `--color-amber`                  | `#f5b942` | Warning / amber indicator                                                            |

### Borders & Lines

- `--color-line` / `--ld-line`: `rgba(6, 22, 42, 0.12)` (`#06162a1f`)
- `--color-line-soft`: `rgba(6, 22, 42, 0.07)`
- Bento card outer border: `2px solid #06162a16`
- Interactive element borders (windows, keycaps): `2px`–`2.5px solid #06162a`
- Header pill border: `border-ink/10` (`1px solid rgba(6, 22, 42, 0.10)`)

### Footer Dark-Surface Tokens (`.ld-foot2`)

- `--foot-bg`: `#06162a` (`--color-ink`)
- `--foot-surface`: `#0e2644` (`--color-ink-soft`)
- `--foot-border`: `#1b3350` (`--color-ink-mute`)
- `--foot-text`: `#faf7ec` (measured contrast on `#06162a`: `16.94:1`)
- `--foot-text-secondary`: `#d7d5cc` (measured contrast on `#06162a`: `12.35:1`)
- `--foot-text-muted`: `#9aa7b8` (measured contrast on `#06162a`: `7.43:1`)
- `--foot-accent`: `#50efa7` (measured contrast with `#06162a`: `12.32:1`)
- `--foot-watermark`: `#102744`

---

## 3. Typography & Hierarchy

### Font Families

| Role               | Variable           | Stack                                                                    |
| ------------------ | ------------------ | ------------------------------------------------------------------------ |
| Display / Headings | `--font-display`   | `"Bricolage Grotesque", "Figtree", ui-sans-serif, system-ui, sans-serif` |
| Editorial Accent   | `--font-editorial` | `"EB Garamond", Georgia, "Times New Roman", serif`                       |
| Body / UI          | `--font-sans`      | `"Figtree", ui-sans-serif, system-ui, sans-serif`                        |
| Monospace / Code   | `--font-mono`      | `"JetBrains Mono", ui-monospace, SFMono-Regular, Menlo, monospace`       |

Indic scripts load dedicated font classes in [`src/styles/scripts.css`](src/styles/scripts.css) via `SCRIPT_FONT_CLASS` (`script-latin`, `script-devanagari`, `script-bangla`, `script-tamil`, `script-telugu`, `script-gujarati`, `script-kannada`, `script-malayalam`, `script-gurmukhi`).

### Type Scale

| Element                      | Font                               | Size                           | Weight      | Line Height  | Tracking   |
| ---------------------------- | ---------------------------------- | ------------------------------ | ----------- | ------------ | ---------- |
| Hero Wordmark                | Script / `--font-display`          | `clamp(3.2rem, 6.4vw, 4.9rem)` | `800`       | `1`          | `-0.04em`  |
| Hero `<h1>`                  | `--font-editorial` (`<em>` italic) | `clamp(2.8rem, 5.5vw, 4.7rem)` | `500`       | `1.02`       | `-0.02em`  |
| Section `<h2>` (`.ld-h2`)    | `--font-display`                   | `clamp(34px, 5vw, 62px)`       | `700`–`800` | `1.04`       | `-0.02em`  |
| Bento Card `<h3>`            | `--font-sans` (`<strong>` `700`)   | `19px`                         | `500`       | `1.45`       | `normal`   |
| Section Lede (`.ld-lede`)    | `--font-sans`                      | `18px`                         | `400`–`500` | `1.55`–`1.6` | `normal`   |
| Body Base                    | `--font-sans`                      | `16px`                         | `400`       | `1.6`        | `normal`   |
| Footer Column Heading (`h4`) | `--font-sans`                      | `12px` uppercase               | `700`       | `1.25`       | `0.1em`    |
| Footer Links / Copy          | `--font-sans`                      | `15px`–`15.5px`                | `400`       | `1.4`–`1.5`  | `normal`   |
| Small / Pill / Tab Labels    | `--font-sans`                      | `11.5px`–`14px`                | `600`–`700` | `1.2`–`1.4`  | `normal`   |
| Footer Watermark             | `--font-display`                   | `clamp(76px, 14vw, 178px)`     | `800`       | `0.88`       | `-0.045em` |

---

## 4. Layout, Spacing, Grids & Chrome

### Page Containers & Section Rhythm

- **Standard page container (`.container-page`)**: `max-width: 1200px`, centered with `margin-inline: auto`, `padding-inline: 20px` (`32px` at `>= 768px`).
- **Sections wrapper (`.ld-wrap`)**: `max-width: 1180px`, `margin: 0 auto`, `padding: 0 24px`.
- **Vertical section spacing (`.ld-sec`)**: `padding-top: 110px` (`section-y`: `84px` mobile, `112px` desktop).
- **Lede spacing (`.ld-lede`)**: `max-width: 62ch`, `margin: 16px auto 34px`, centered.
- **Sticky scroll offset**: `html { scroll-padding-top: 88px; }`.

### Sticky Header (`SiteHeader`)

- Floating pill container: `sticky top-0 z-50 px-4 pt-3 sm:px-6`.
- Bar dimensions: `h-[52px]`, `max-width: 1120px`, `rounded-full`, `p-[5px]`, `backdrop-blur-xl`, `bg-cream/82` (over green hero) or `bg-cream/90` (over cream).
- Three balanced flex zones (`BrandMark` left `flex-1`, `SiteNav` center, `GitHub` + `Download` CTA right `flex-1`).
- Right CTA pill matches bar padding (`h-10`, `min-h-0`, `py-0`, `5px` outer bar inset = uniform top/right/bottom margin).

### Bento Grid (`FeaturesSection`)

- Desktop (`> 920px`): `grid-template-columns: repeat(3, minmax(0, 1fr))`, `gap: 20px`, `margin-top: 44px`.
- Tablet (`<= 920px`): `repeat(2, minmax(0, 1fr))`; hero tile spans 2 columns.
- Mobile (`<= 760px`): `1fr`; `min-height: 0`, `padding: 24px`.
- Tile padding & radius: `border-radius: 30px`, `padding: 28px`, `min-height: 330px`, `gap: 22px`.

### Footer (`PageFooter` / `.ld-foot2`)

- Outer container: `max-width: 1180px`, `padding: 20px 24px 36px` (`12px 16px 28px` mobile).
- Dark card shell (`.ld-foot2-shell`): `border-radius: 32px` (`26px` mobile), `padding-block: 48px 24px`, `padding-inline: 48px` (`32px 20px` / `22px` mobile).
- Columns (`.ld-fcols`): `grid-template-columns: minmax(0, 1.5fr) repeat(3, minmax(0, 1fr))`, `column-gap: 44px`, `row-gap: 32px`, `align-items: start`.
- Mobile (`<= 760px`): `repeat(2, minmax(0, 1fr))` with `.ld-fb` and the last `.ld-fcol` (`Open Source`) spanning `1 / -1`.

### Responsive Breakpoints

- `920px`: Bento grid switches from 3 columns to 2 columns.
- `860px`: Alternating how-it-works, privacy, and open-source grids collapse to 1 column; orbital language ring becomes wrapped flex pills.
- `768px` (`md:`): Container padding increases from `20px` to `32px`; `.section-y` increases from `84px` to `112px`.
- `760px`: Bento collapses to 1 column, keycaps tighten, footer switches to 2-column mobile grid.
- `640px` (`sm:`): Header label adjustments, settings tour compact icon sidebar, vertical release roadmap line.

---

## 5. Radii, Borders & Elevation

- **Border radii**:
  - Pills / Buttons / Status badges: `99px` / `9999px`
  - Hero / Bento / Footer cards: `30px`–`32px` (`--radius-4xl`: `2rem`, `--radius-5xl`: `2.75rem`)
  - Inner mockups / key stages: `18px`–`20px`
  - Fields / Keycaps: `14px` (`.ld-bento-field`, `<kbd>`)
  - Small copy buttons / focus ring: `6px`–`10px`
- **Shadows**:
  - `--shadow-card`: `0 1px 2px rgba(6, 22, 42, 0.04), 0 12px 32px -18px rgba(6, 22, 42, 0.22)`
  - `--shadow-float`: `0 24px 60px -28px rgba(6, 22, 42, 0.38)`
  - `--shadow-pill`: `0 18px 36px -14px rgba(6, 22, 42, 0.55), 0 2px 0 rgba(6, 22, 42, 0.2)`
  - Keycap 3D lip: `0 5px 0 #06162a` (idle) -> `translateY(4px)` + `0 1px 0 #06162a` (pressed)

---

## 6. Motion & Interaction Rules

Defined in [`src/constants/motion.ts`](src/constants/motion.ts) and [`src/styles/sections.css`](src/styles/sections.css).

- **Easing & Durations**:
  - `SMOOTH_EASE`: `[0.16, 1, 0.3, 1]`
  - `--ease-smooth-out`: `cubic-bezier(0.22, 1, 0.36, 1)`
  - `--ease-out`: `cubic-bezier(0.23, 1, 0.32, 1)`
  - `--duration-quick`: `150ms` (press feedback, color shifts, hover contrast)
  - `--duration-fast`: `250ms` (small panel/text reveals)
  - Wordmark swap: `0.65s` with `opacity`, `x: +-28`, `filter: blur(8px)`
  - Window swap: `0.55s` with `opacity`, `y: +12/-10`, `scale: 0.992`
- **Springs**:
  - Floating pill: `stiffness: 180`, `damping: 26`, `mass: 1`
  - Shared-element pill tabs (`BentoKeysTile`, `BentoScriptsTile`): `type: "spring"`, `duration: 0.35`–`0.36`, `bounce: 0`
  - Switch thumb (`BentoControlsTile`): `type: "spring"`, `duration: 0.28`, `bounce: 0.14` (`animate={{ x }}`)
- **Performance & Accessibility Guards**:
  - Animate GPU-composited properties only (`transform`, `opacity`, `filter`).
  - Gate hover states behind `@media (hover: hover) and (pointer: fine)`.
  - Never shrink a button on `:hover`; reserve `scale(0.95-0.97)` strictly for `:active` press feedback so hover clarifies/lifts and press compresses.
  - Define `border-radius` on the resting card rule, never only inside `:hover`, so background fills never snap corners on pointer entry.
  - Honor `prefers-reduced-motion: reduce` in both JS (`usePrefersReducedMotion`) and CSS (`index.css`).

---

## 7. Landing Page Section Order (`HomePage`)

1. `MascotIntro` — brief animated mascot entrance (`Skip intro` button)
2. `SiteHeader` — sticky pill navigation (`How it works`, `Languages`, `FAQ`, `GitHub`, `Download`)
3. `HeroSection` — green backdrop (`bg-green`), switching native wordmark, editorial headline, `Download BakBak` / `See languages` CTAs, and live `LanguagePreview` mockup
4. `MarqueeSection` — dual-row continuous language + mixed-speech ribbon
5. `HowSection` — 3-step hold, mix, release walkthrough
6. `RawCleanSection` — spoken input to punctuated output animation
7. `RaceSection` — voice vs keyboard typing speed comparison
8. `PlaygroundSection` — interactive Hold-to-Talk simulation with `BakBakMascot` and `FloatingPill`
9. `RingSection` — 11-language interactive orbital selector
10. `FeaturesSection` — 5-tile interactive Bento Grid
11. `SettingsTourSection` — animated Languages & General settings tour
12. `UsesSection` — 6 everyday writing use cases
13. `PrivacySection` — interactive simulated Wi-Fi toggle demonstrating offline operation
14. `OpenSection` — GPL-3.0 open-source summary and GitHub link
15. `FaqSection` — 6 product & workflow FAQs
16. `ClosingSection` — closing mascot + `Download BakBak` CTA
17. `DownloadSection` — OS preview bar, Linux/Windows/macOS roadmap, Linux install tabs, and expandable Wayland/X11 setup notes
18. `PageFooter` — dark rounded card with brand actions, 3 columns (including author credentials), and centered `BakBak` watermark
