# DESIGN.md — Material Design 3 · Apple-inspired Color Theme

Design-system spec for building interfaces in Google's Material Design 3 (M3), themed with a clean, Apple-inspired system palette. Written for people and AI coding agents. Structure, roles, state, shape, and motion follow M3. Colors are generated from the brand palette below.

Canonical M3 reference: https://m3.material.io. Verify against it when exact values matter.

---

## 1. Principles

1. **Calm and encouraging.** Neutral grays, cool whites, restrained blue accents. Nothing shouts.
2. **Role-based, not value-based.** Reference tokens by role (`on-primary-container`), never raw hex, in components.
3. **Accent sparingly.** System Yellow is a highlighter, not a fill color. One highlight per view.
4. **Adaptive.** Layouts respond to window size classes.
5. **Accessible by default.** Contrast, 48dp targets, visible focus, reduced motion.

---

## 2. Brand palette

| Name | Role | Hex | Use |
|---|---|---|---|
| System Blue | Primary (brand) | `#007AFF` | Brand color, large fills, icons, illustrations |
| System Gray Tint | Secondary | `#E5E5EA` | Soft backgrounds, cards, selected states |
| System Yellow | Accent (tertiary) | `#FFCC00` | Highlights only. Bright, restrained |
| Off White | Background | `#F5F5F7` | Neutral off-white page background (never pure white) |

Extended colors (categories, subjects, tags, charts, illustration):

| Name | Hex | Feel |
|---|---|---|
| System Blue | `#007AFF` | Clear, reliable, organized |
| System Orange | `#FF9500` | Warm, energetic |
| System Green | `#34C759` | Fresh, positive |
| System Purple | `#AF52DE` | Expressive, modern |

### Contrast decisions (important)

Measured against WCAG 2.x contrast ratios:

- **System Blue `#007AFF` is 4.02:1 against white and 3.69:1 against Off White.** It passes 3:1 for large icons and UI boundaries but fails 4.5:1 for white body text. The light `primary` role uses deeper blue `#0062CC` (5.80:1 with white). The `brand` token remains available for decorative fills, icons, illustrations, and charts.
- **System Yellow is 1.39:1 against Off White.** Never use it for text, thin borders, or as the only indicator. Use it as a filled highlight with dark text (`#211900`, 11.54:1).
- **System Gray Tint is 1.15:1 against Off White.** It reads as a soft tint, not a boundary. Selected states using it must also change something non-color: bold label, filled icon, or a 1px `primary` outline.
- The four extended colors are mid-tone. Use their source hex for decorative fills only. For text or icons on light surfaces use their `color` role (accessible darker shade), and for chips/tags use `color-container` with `on-color-container`.

---

## 3. Color

### 3.1 How it works

M3 maps color **roles** to paired palette values. This theme adapts Apple-inspired colors to M3 roles; it is not an official Apple color scheme. Every surface role has an `on-*` role for content on top of it. Always use the pair.

| Surface role | Content role |
|---|---|
| `primary` | `on-primary` |
| `primary-container` | `on-primary-container` |
| `secondary` / `secondary-container` | `on-secondary` / `on-secondary-container` |
| `tertiary` / `tertiary-container` | `on-tertiary` / `on-tertiary-container` |
| `error` / `error-container` | `on-error` / `on-error-container` |
| `surface*` | `on-surface`, `on-surface-variant` |
| `inverse-surface` | `inverse-on-surface`, `inverse-primary` |

Generation: primary palette from blue `#007AFF`; secondary from the same hue at low chroma; tertiary from System Yellow; neutrals tinted toward the neutral hue of Off White; error is standard red. Three roles are pinned to brand values: `surface` = Off White, `secondary-container` = System Gray Tint, `tertiary-container` = System Yellow.

### 3.2 Scheme

| Role | Light | Dark |
|---|---|---|
| brand (custom) | `#007AFF` | `#007AFF` |
| primary | `#0062CC` | `#409CFF` |
| on-primary | `#FFFFFF` | `#000000` |
| primary-container | `#D6E8FF` | `#00366F` |
| on-primary-container | `#00254D` | `#D6E8FF` |
| secondary | `#58585E` | `#C7C7CC` |
| on-secondary | `#FFFFFF` | `#1C1C1E` |
| secondary-container | `#E5E5EA` (System Gray Tint) | `#3A3A3C` |
| on-secondary-container | `#1C1C1E` | `#F2F2F7` |
| tertiary | `#805000` | `#FFD60A` |
| on-tertiary | `#FFFFFF` | `#332600` |
| tertiary-container | `#FFCC00` (System Yellow) | `#594500` |
| on-tertiary-container | `#211900` | `#FFE88A` |
| error | `#C5221F` | `#FF6961` |
| on-error | `#FFFFFF` | `#490000` |
| error-container | `#FFE5E3` | `#790D0D` |
| on-error-container | `#410002` | `#FFE5E3` |
| surface / background | `#F5F5F7` (Off White) | `#000000` |
| on-surface / on-background | `#1D1D1F` | `#F5F5F7` |
| surface-variant | `#E5E5EA` | `#3A3A3C` |
| on-surface-variant | `#48484A` | `#C7C7CC` |
| surface-dim | `#D1D1D6` | `#000000` |
| surface-bright | `#F5F5F7` | `#3A3A3C` |
| surface-container-lowest | `#FFFFFF` | `#000000` |
| surface-container-low | `#F2F2F7` | `#1C1C1E` |
| surface-container | `#ECECF0` | `#242426` |
| surface-container-high | `#E5E5EA` | `#2C2C2E` |
| surface-container-highest | `#D1D1D6` | `#3A3A3C` |
| outline | `#767680` | `#98989D` |
| outline-variant | `#C7C7CC` | `#48484A` |
| inverse-surface | `#2C2C2E` | `#F5F5F7` |
| inverse-on-surface | `#F2F2F7` | `#2C2C2E` |
| inverse-primary | `#409CFF` | `#0062CC` |
| scrim / shadow | `#000000` | `#000000` |

Checked ratios (light): `on-surface` on Off White 15.46:1; `on-surface-variant` on Off White 8.38:1; `primary` on Off White 5.33:1; `primary` on System Gray Tint 4.62:1; `outline` on Off White 4.13:1.

### 3.3 Custom (extended) color roles

Each extended color gets four roles, like a mini M3 palette. Source hex is an Apple-inspired system color.

| Color | Source | Light: color / on / container / on-container | Dark: color / on / container / on-container |
|---|---|---|---|
| System Blue | `#007AFF` | `#005CBF` / `#FFFFFF` / `#D6E8FF` / `#00254D` | `#64A8FF` / `#00254D` / `#00366F` / `#D6E8FF` |
| System Orange | `#FF9500` | `#874900` / `#FFFFFF` / `#FFE8CC` / `#402000` | `#FFB340` / `#402000` / `#663800` / `#FFE8CC` |
| System Green | `#34C759` | `#217A36` / `#FFFFFF` / `#D9F8DF` / `#092E13` | `#30D158` / `#092E13` / `#164D25` / `#D9F8DF` |
| System Purple | `#AF52DE` | `#8034A6` / `#FFFFFF` / `#F3E2FC` / `#300D45` | `#BF5AF2` / `#300D45` / `#55216F` / `#F3E2FC` |

These are not harmonized toward primary, so they keep the system color hues. If they feel too loud next to blue, harmonize them with `Blend.harmonize` from `@material/material-color-utilities`.

### 3.4 Where each color goes

| Need | Use |
|---|---|
| Main action (filled button, FAB icon, links, active tab line) | `primary` / `on-primary` |
| Page background | `surface` (Off White) |
| Cards, panels, grouped content | `surface-container-lowest` (white lift) or `secondary-container` (System Gray Tint) |
| Selected nav item, selected chip, active list row | `secondary-container` + non-color cue |
| Highlight: new, starred, streak, marker-style emphasis | `tertiary-container` with `on-tertiary-container`. Max one per view |
| Subject / category tags, chart series, illustrations | Extended color `container` + `on-container` |
| Large brand surfaces, hero illustration, empty-state art | `brand` `#007AFF` |
| Errors, destructive actions | `error` roles only. Do not use System Orange for errors (reserved for categories) |

---

## 4. Typography

Typeface is unchanged from M3 defaults: **Roboto**. To give the theme a more academic voice, set a different `--md-ref-typeface-brand` for Display/Headline only; keep the scale and roles. Use sentence case. Avoid all-caps labels.

| Role | Size / Line height (px) | Weight | Tracking (px) |
|---|---|---|---|
| Display Large | 57 / 64 | 400 | -0.25 |
| Display Medium | 45 / 52 | 400 | 0 |
| Display Small | 36 / 44 | 400 | 0 |
| Headline Large | 32 / 40 | 400 | 0 |
| Headline Medium | 28 / 36 | 400 | 0 |
| Headline Small | 24 / 32 | 400 | 0 |
| Title Large | 22 / 28 | 400 | 0 |
| Title Medium | 16 / 24 | 500 | 0.15 |
| Title Small | 14 / 20 | 500 | 0.1 |
| Body Large | 16 / 24 | 400 | 0.5 |
| Body Medium | 14 / 20 | 400 | 0.25 |
| Body Small | 12 / 16 | 400 | 0.4 |
| Label Large | 14 / 20 | 500 | 0.1 |
| Label Medium | 12 / 16 | 500 | 0.5 |
| Label Small | 11 / 16 | 500 | 0.5 |

- Display for short hero text, Headline for sections, Title for subheads and app bars, Body for reading, Label for buttons, chips, tabs.
- Body line length 40–75 characters.
- Use `rem`/`sp` so text scales with user settings.

---

## 5. Shape

| Token | Radius |
|---|---|
| `shape-none` | 0 |
| `shape-extra-small` | 4px |
| `shape-small` | 8px |
| `shape-medium` | 12px |
| `shape-large` | 16px |
| `shape-extra-large` | 28px |
| `shape-full` | 9999px |

Mapping: buttons, search bar, switches, nav indicators → full; cards → medium; chips → small; text fields → extra-small; dialogs and bottom sheets (top) → extra-large; FAB → large; menus → extra-small. Shape signals component type; do not apply one radius to everything.

---

## 6. Elevation

M3 separates regions with **tonal surface color first**, shadow second. On Off White, a `surface-container-lowest` (white) card or a `secondary-container` card is usually enough with no shadow.

| Level | Elevation | Typical use |
|---|---|---|
| 0 | 0dp | Filled/outlined cards, flat surfaces |
| 1 | 1dp | Elevated card, modal drawer |
| 2 | 3dp | Menus, navigation bar, scrolled app bar |
| 3 | 6dp | FAB, dialogs |
| 4 | 8dp | Rare |
| 5 | 12dp | Dragged items |

```
level1: 0 1px 2px rgba(0,0,0,.30), 0 1px 3px 1px rgba(0,0,0,.15)
level2: 0 1px 2px rgba(0,0,0,.30), 0 2px 6px 2px rgba(0,0,0,.15)
level3: 0 1px 3px rgba(0,0,0,.30), 0 4px 8px 3px rgba(0,0,0,.15)
```

---

## 7. Layout and spacing

- **Base unit** 4dp. Steps: 4, 8, 12, 16, 24, 32, 48.
- **Touch targets** ≥ 48 × 48dp with ≥ 8dp between targets.

| Class | Width | Columns | Margin | Navigation |
|---|---|---|---|---|
| Compact | < 600dp | 4 | 16dp | Navigation bar |
| Medium | 600–839dp | 8 | 24dp | Navigation rail |
| Expanded | 840–1199dp | 12 | 24dp | Rail or standing drawer |
| Large | 1200–1599dp | 12 | 24dp | Standing drawer |
| Extra-large | ≥ 1600dp | 12 | 24dp+ | Standing drawer, capped content width |

Reflow panes (list-detail, supporting pane) rather than scaling them. Cap reading width on large screens.

---

## 8. Motion

```
--md-sys-motion-easing-standard:               cubic-bezier(0.2, 0, 0, 1);
--md-sys-motion-easing-standard-decelerate:    cubic-bezier(0, 0, 0, 1);
--md-sys-motion-easing-standard-accelerate:    cubic-bezier(0.3, 0, 1, 1);
--md-sys-motion-easing-emphasized-decelerate:  cubic-bezier(0.05, 0.7, 0.1, 1);
--md-sys-motion-easing-emphasized-accelerate:  cubic-bezier(0.3, 0, 0.8, 0.15);
```

| Token | ms | Token | ms |
|---|---|---|---|
| short1 | 50 | medium4 | 400 |
| short2 | 100 | long1 | 450 |
| short3 | 150 | long2 | 500 |
| short4 | 200 | long3 | 550 |
| medium1 | 250 | long4 | 600 |
| medium2 | 300 | medium3 | 350 |

- Entering elements decelerate; exiting elements accelerate.
- Utility changes (ripple, toggle, chip): 100–200ms. Container transforms and page transitions: 300–500ms.
- Motion responds to user input; no decorative looping animation.
- Respect `prefers-reduced-motion`.

---

## 9. Interaction states

State layer = overlay in the component's content color.

| State | Opacity |
|---|---|
| Hover | 8% |
| Focus | 10% |
| Pressed | 10% plus ripple |
| Dragged | 16% |
| Disabled content | 38% of `on-surface` |
| Disabled container | 12% of `on-surface` |

Focus must be visible: 3dp ring in `secondary`, 2dp offset. Never rely on color alone for state.

---

## 10. Components

### Actions
- **Buttons** (height 40, padding 24, shape full, Label Large): Filled (`primary`/`on-primary`), Tonal (`secondary-container`/`on-secondary-container`), Elevated (`surface-container-lowest`, `primary` text, level 1), Outlined (1px `outline`, `primary` text), Text. One filled button per view.
- **FAB:** 56dp, shape large, `primary-container`/`on-primary-container`, level 3.
- **Icon buttons:** 40dp visual, 48dp target. Standard, filled, tonal, outlined, toggle.
- **Segmented buttons:** 40dp, 2–5 segments, selected = `secondary-container`.

### Containment
- **Cards:** shape medium. Elevated (`surface-container-lowest`, level 1), filled (`secondary-container` for gray-tinted cards, or `surface-container-high`), outlined (`surface` + 1px `outline-variant`). Padding 16.
- **Dialogs:** shape extra-large, `surface-container-high`, 280–560 wide, padding 24.
- **Bottom sheets:** top corners extra-large, `surface-container-low`.
- **Dividers:** 1px `outline-variant`.
- **Lists:** 56 / 72 / 88dp min height, 16dp horizontal padding.

### Navigation
- **Navigation bar** (compact): height 80, 3–5 destinations, indicator 64 × 32 in `secondary-container`, selected icon filled plus bold label (needed because the gray tint is faint on Off White).
- **Navigation rail:** width 80. **Navigation drawer:** width 360.
- **Top app bar:** small 64, medium 112, large 152. Background `surface`, tonal elevation on scroll.
- **Tabs:** 48dp tall, 3dp `primary` indicator.
- **Search bar:** height 56, shape full, `surface-container-high`.

### Selection and input
- **Text fields:** height 56. Filled (`surface-container-highest`, 1px bottom line) or outlined (1px `outline`, 2px `primary` focused). Errors use `error`.
- **Chips:** height 32, shape small. Selected filter chip: `secondary-container` + check icon. Subject tags: extended color `container`/`on-container`.
- **Checkbox** 18dp, **radio** 20dp, **switch** 52 × 32 (`primary` track on).
- **Menus:** shape extra-small, `surface-container`, level 2, item height 48.

### Communication
- **Snackbar:** `inverse-surface`/`inverse-on-surface`, min height 48.
- **Badges:** 6dp dot or 16dp count, `error`.
- **Progress:** linear 4dp, circular 48dp, `primary` on `secondary-container` track.
- **Highlight marker** (custom): `tertiary-container` background, `on-tertiary-container` text, shape small, padding 4 × 8. One per view.

---

## 11. Iconography

Material Symbols (variable), outlined by default, weight 400, 24dp. Filled variant for selected state. Icons need a label or `aria-label`; decorative icons are `aria-hidden`. Large decorative icons may use `brand`.

---

## 12. Accessibility

- Text contrast ≥ 4.5:1 (3:1 for large text and UI boundaries). Use the paired `on-*` roles.
- Do not use `brand` (`#007AFF`) or System Yellow for body-size text or thin lines.
- Touch targets ≥ 48dp; keyboard navigation with visible focus; semantic roles; dialogs trap and restore focus.
- Dark theme, 200% font scaling, and reduced motion must all work.
- Selected, error, and success states need an icon or text cue, not color alone.

---

## 13. Implementation

### 13.1 CSS tokens

```css
:root {
  /* Brand */
  --brand: #007AFF;

  /* Core roles (light) */
  --md-sys-color-primary: #0062CC;
  --md-sys-color-on-primary: #FFFFFF;
  --md-sys-color-primary-container: #D6E8FF;
  --md-sys-color-on-primary-container: #00254D;
  --md-sys-color-secondary: #58585E;
  --md-sys-color-on-secondary: #FFFFFF;
  --md-sys-color-secondary-container: #E5E5EA;      /* System Gray Tint */
  --md-sys-color-on-secondary-container: #1C1C1E;
  --md-sys-color-tertiary: #805000;
  --md-sys-color-on-tertiary: #FFFFFF;
  --md-sys-color-tertiary-container: #FFCC00;       /* System Yellow */
  --md-sys-color-on-tertiary-container: #211900;
  --md-sys-color-error: #C5221F;
  --md-sys-color-on-error: #FFFFFF;
  --md-sys-color-error-container: #FFE5E3;
  --md-sys-color-on-error-container: #410002;
  --md-sys-color-surface: #F5F5F7;                  /* Off White */
  --md-sys-color-on-surface: #1D1D1F;
  --md-sys-color-surface-variant: #E5E5EA;
  --md-sys-color-on-surface-variant: #48484A;
  --md-sys-color-surface-container-lowest: #FFFFFF;
  --md-sys-color-surface-container-low: #F2F2F7;
  --md-sys-color-surface-container: #ECECF0;
  --md-sys-color-surface-container-high: #E5E5EA;
  --md-sys-color-surface-container-highest: #D1D1D6;
  --md-sys-color-outline: #767680;
  --md-sys-color-outline-variant: #C7C7CC;
  --md-sys-color-inverse-surface: #2C2C2E;
  --md-sys-color-inverse-on-surface: #F2F2F7;
  --md-sys-color-inverse-primary: #409CFF;
  --md-sys-color-scrim: #000000;

  /* Extended colors (light) */
  --blue: #005CBF;        --on-blue: #FFFFFF;        --blue-container: #D6E8FF;        --on-blue-container: #00254D;
  --terracotta: #874900;  --on-terracotta: #FFFFFF;  --terracotta-container: #FFE8CC;  --on-terracotta-container: #402000;
  --olive: #217A36;       --on-olive: #FFFFFF;       --olive-container: #D9F8DF;       --on-olive-container: #092E13;
  --lavender: #8034A6;    --on-lavender: #FFFFFF;    --lavender-container: #F3E2FC;    --on-lavender-container: #300D45;

  /* Shape */
  --md-sys-shape-corner-extra-small: 4px;
  --md-sys-shape-corner-small: 8px;
  --md-sys-shape-corner-medium: 12px;
  --md-sys-shape-corner-large: 16px;
  --md-sys-shape-corner-extra-large: 28px;
  --md-sys-shape-corner-full: 9999px;

  /* Type */
  --md-ref-typeface-brand: Roboto, system-ui, sans-serif;
  --md-ref-typeface-plain: Roboto, system-ui, sans-serif;

  /* Motion */
  --md-sys-motion-easing-standard: cubic-bezier(0.2, 0, 0, 1);
  --md-sys-motion-easing-emphasized-decelerate: cubic-bezier(0.05, 0.7, 0.1, 1);
  --md-sys-motion-easing-emphasized-accelerate: cubic-bezier(0.3, 0, 0.8, 0.15);
  --md-sys-motion-duration-short2: 100ms;
  --md-sys-motion-duration-medium2: 300ms;
}

@media (prefers-color-scheme: dark) {
  :root {
    --md-sys-color-primary: #409CFF;
    --md-sys-color-on-primary: #000000;
    --md-sys-color-primary-container: #00366F;
    --md-sys-color-on-primary-container: #D6E8FF;
    --md-sys-color-secondary: #C7C7CC;
    --md-sys-color-on-secondary: #1C1C1E;
    --md-sys-color-secondary-container: #3A3A3C;
    --md-sys-color-on-secondary-container: #F2F2F7;
    --md-sys-color-tertiary: #FFD60A;
    --md-sys-color-on-tertiary: #332600;
    --md-sys-color-tertiary-container: #594500;
    --md-sys-color-on-tertiary-container: #FFE88A;
    --md-sys-color-error: #FF6961;
    --md-sys-color-on-error: #490000;
    --md-sys-color-error-container: #790D0D;
    --md-sys-color-on-error-container: #FFE5E3;
    --md-sys-color-surface: #000000;
    --md-sys-color-on-surface: #F5F5F7;
    --md-sys-color-surface-variant: #3A3A3C;
    --md-sys-color-on-surface-variant: #C7C7CC;
    --md-sys-color-surface-container-lowest: #000000;
    --md-sys-color-surface-container-low: #1C1C1E;
    --md-sys-color-surface-container: #242426;
    --md-sys-color-surface-container-high: #2C2C2E;
    --md-sys-color-surface-container-highest: #3A3A3C;
    --md-sys-color-outline: #98989D;
    --md-sys-color-outline-variant: #48484A;
    --md-sys-color-inverse-surface: #F5F5F7;
    --md-sys-color-inverse-on-surface: #2C2C2E;
    --md-sys-color-inverse-primary: #0062CC;

    --blue: #64A8FF;        --on-blue: #00254D;        --blue-container: #00366F;        --on-blue-container: #D6E8FF;
    --terracotta: #FFB340;  --on-terracotta: #402000;  --terracotta-container: #663800;  --on-terracotta-container: #FFE8CC;
    --olive: #30D158;       --on-olive: #092E13;       --olive-container: #164D25;       --on-olive-container: #D9F8DF;
    --lavender: #BF5AF2;    --on-lavender: #300D45;    --lavender-container: #55216F;    --on-lavender-container: #F3E2FC;
  }
}

body {
  background: var(--md-sys-color-surface);
  color: var(--md-sys-color-on-surface);
  font: 400 16px/24px var(--md-ref-typeface-plain);
}
```

### 13.2 Filled button with state layer

```css
.md-filled-button {
  height: 40px; padding: 0 24px; border: 0; position: relative; cursor: pointer;
  border-radius: var(--md-sys-shape-corner-full);
  background: var(--md-sys-color-primary);
  color: var(--md-sys-color-on-primary);
  font: 500 14px/20px var(--md-ref-typeface-plain); letter-spacing: .1px;
}
.md-filled-button::after {
  content: ""; position: absolute; inset: 0; border-radius: inherit; opacity: 0;
  background: var(--md-sys-color-on-primary);
  transition: opacity var(--md-sys-motion-duration-short2) var(--md-sys-motion-easing-standard);
}
.md-filled-button:hover::after { opacity: .08; }
.md-filled-button:focus-visible::after, .md-filled-button:active::after { opacity: .10; }
.md-filled-button:focus-visible { outline: 3px solid var(--md-sys-color-secondary); outline-offset: 2px; }
.md-filled-button:disabled {
  background: color-mix(in srgb, var(--md-sys-color-on-surface) 12%, transparent);
  color: color-mix(in srgb, var(--md-sys-color-on-surface) 38%, transparent);
}
```

### 13.3 Highlight marker and subject tag

```css
.highlight {
  background: var(--md-sys-color-tertiary-container);
  color: var(--md-sys-color-on-tertiary-container);
  border-radius: var(--md-sys-shape-corner-small); padding: 4px 8px;
  font: 500 12px/16px var(--md-ref-typeface-plain);
}
.tag-math { background: var(--blue-container); color: var(--on-blue-container); }
.tag-art  { background: var(--terracotta-container); color: var(--on-terracotta-container); }
.tag-nature { background: var(--olive-container); color: var(--on-olive-container); }
.tag-music  { background: var(--lavender-container); color: var(--on-lavender-container); }
```

### 13.4 Libraries

| Platform | Use |
|---|---|
| Web | `@material/web`, `@material/material-color-utilities` |
| Android | Jetpack Compose `androidx.compose.material3` with a custom `ColorScheme` from the tables above |
| Flutter | `useMaterial3: true` with `ColorScheme(...)` built from the tables above (not `fromSeed`, so the pinned Gray Tint, Yellow, and Off White values hold) |

---

## 14. Rules for AI agents

**Do**
- Use tokens by role; define light and dark themes together.
- Pair every surface with its `on-*` role.
- Use Off White as the page background and `surface-container-lowest` (white) for lifted cards.
- Use `primary` (`#0062CC`) for actions, `brand` (`#007AFF`) for large decorative areas.
- Use System Gray Tint for soft cards and selected states, with a non-color cue.
- Use System Yellow for one highlight per view, with `on-tertiary-container` text.
- Use extended colors for subject/category tagging with their `container` roles.
- Use sentence case, one filled button per view, 48dp targets, and state layers with visible focus.

**Don't**
- Put white text on `#007AFF` or System Yellow.
- Use System Yellow, Gray Tint, or the raw extended swatches for text, borders, or sole state indicators.
- Use pure white (`#FFFFFF`) as the page background.
- Use System Orange for error or destructive states.
- Hardcode hex values in components.
- Apply one corner radius everywhere.
- Add decorative animation.
- Use all-caps labels.

**Checklist before shipping**
- [ ] Light and dark themes render with correct contrast
- [ ] Layout verified at compact, medium, and expanded widths
- [ ] Interactive elements have hover, focus, pressed, disabled states
- [ ] Selected states have a non-color cue
- [ ] System Yellow appears at most once per view
- [ ] Keyboard navigation works; text scales to 200%
- [ ] `prefers-reduced-motion` respected

---

## 15. Customizing

1. To rebrand, change the blue seed and regenerate tones 10/20/30/40/80/90/100 for each palette with `material-color-utilities`.
2. Keep the three pinned values (Off White surface, Gray Tint secondary-container, Yellow tertiary-container) or replace them deliberately.
3. Add new categories as extended colors with the same four roles in both themes.
4. Keep structure, spacing, state, and motion rules unchanged.
