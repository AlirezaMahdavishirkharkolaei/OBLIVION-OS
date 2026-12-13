# NYXOR Design System

Every visual value in the command center comes from one QML singleton,
`frontend/qml/themes/Theme.qml`. Components never hard-code colours, sizes or durations.

## Identity

- Name: **NYXOR**. Tagline: **ANALYZE • PROTECT • PREVAIL**.
- Name: **NYXOR** (wordmark with the X in cyan).
- Mark: a segmented outer ring, an inner ring and a core, crossed by two blades that form the
  X of NYXOR. Original geometry; no characters, helmets, skulls or hooded figures.
- Mood: dark glass panels over a deep-space background, cyan light, thin corner brackets,
  restrained glow. Inspired by cinematic holographic interfaces, without copying any of them.

## Colour

| Token | Hex | Use |
|---|---|---|
| `obsidian` | `#05090D` | App background |
| `graphite` | `#0B1219` | Panel base (alpha = `panelOpacity`) |
| `cyan` | `#00D9FF` | Primary accent, focus, active nav |
| `iceBlue` | `#73E8FF` | Highlights, secondary accent |
| `steelBlue` | `#126B91` | Dim rings, inactive graph fill |
| `softWhite` | `#EAF7FC` | Primary text |
| `green` | `#00E59B` | OK / online / healthy |
| `orange` | `#FF9B42` | Warning / review |
| `red` | `#FF394F` | Critical / error / destructive actions |
| `simulation` | `#C38BFF` | Only for the SIMULATION badge, so synthetic data is never mistaken for real data |

Semantic tokens: `surface`, `surfaceRaised`, `surfaceSunken`, `border`, `borderStrong`,
`textPrimary`, `textSecondary`, `textMuted`, `accentSoft`, `hover`, `selected`, `disabled`.
`stateColor(s)` maps `ok/online/healthy`, `warning/medium`, `critical/error/high`, `info` to colours.

Themes: `nyxor-dark` (default), `nyxor-midnight` (bluer graphite) and `high-contrast`
(opaque panels, 2 px borders, brighter secondary text).

## Typography

| Role | Font | Licence |
|---|---|---|
| Display (titles, big numbers) | Orbitron | SIL OFL 1.1 |
| UI text | Rajdhani (Regular, Medium, SemiBold, Bold) | SIL OFL 1.1 |
| Terminal, code, hashes | JetBrains Mono | SIL OFL 1.1 |

Sizes (before scaling): 11, 13, 15, 18, 24, 34, 52 px (`fontXs` to `fontHero`).
All go through `fs(px)` = `px × scale × fontScale`, so UI scale and font scale in Settings apply everywhere.

## Spacing, shape, icons

- 4 px grid: `sp(n)` = `4n × scale`.
- Radii 3 / 6 / 10 px. Border 1 px (2 px in high contrast).
- Icons: 61 line icons in `branding/icons`, 24 px viewBox, 1.6 px stroke, `currentColor`;
  sizes 16 / 22 / 32 / 48 px.

## Motion

`durFast` 120 ms, `durMed` 240 ms, `durSlow` 480 ms, `Easing.OutCubic`.
**Reduced motion** (Settings → Accessibility) sets every duration to 0 and stops the
continuous animations (ring rotation, particles, waveform, pulses).

## Breakpoints

`bpCompact` 1500 px: at 1366×768 the side panels narrow, the AI core shrinks and tiles wrap.
`bpWide` 2200 px: 2560×1440 class. Tested at 1366×768 and 1920×1080.

## Components (`frontend/qml/components`)

| Component | Purpose |
|---|---|
| `GlassPanel` | Translucent panel with optional header, header-right slot and corner brackets |
| `NeonButton` | Primary / secondary / danger / ghost buttons with icon, focus ring, tooltip |
| `MetricCard` | Label + big value (or **N/A**) + unit + sparkline |
| `SystemGraph` | Canvas line/area graph with optional grid |
| `ProgressRing` | Circular gauge (health score, disk) |
| `StatusIndicator` | Coloured dot + label driven by `level` |
| `HolographicRing` | Segmented rotating ring used by the AI core and boot screen |
| `AIWaveform` | Bar waveform for the assistant states |
| `NavigationItem` | Left-nav entry with icon, subtitle and badge |
| `TerminalTab`, `TabBarO` | Tabs for terminals and screens |
| `NotificationCard` | Toast with level colour and dismiss |
| `ConfirmDialog` | Modal confirmation; destructive variant uses red |
| `DataTable` | Sortable list with header row, used for processes, ports, scans |
| `OTextField`, `OSwitch`, `OSlider`, `OComboBox` | Themed form controls |
| `ScreenHeader`, `SectionLabel`, `BodyText`, `KeyValue`, `Badge`, `ScrollText`, `OIcon`, `OToolTip`, `LoadingSpinner` | Layout and text primitives |

Widgets (`frontend/qml/widgets`): `AICore` (procedural core: particles, tick ring, five rings,
waveform; idle / listening / processing / error), `NetworkTopology`, `TerminalView`, `TerminalWorkspace`.

## Rules

1. No fake numbers: a value that cannot be read is shown as **N/A**.
2. Every control does something real or is disabled with a tooltip explaining why.
3. Destructive or privileged actions always go through `ConfirmDialog`.
4. Keyboard: every screen is reachable with Ctrl+1…0; focus is always visible.
