# Asset Catalog

All artwork is original and procedural: SVG written by hand or by
`scripts/generate_icons.py`, raster images rendered by `scripts/generate_assets.py`
(QPainter + NumPy). Re-run those scripts to regenerate everything. No stock images,
no AI-generated images, no third-party artwork other than the OFL fonts.

## Logos (`branding/logos`)

| File | Use |
|---|---|
| `oblivion-logo.svg` | Full logo: mark + wordmark + tagline |
| `oblivion-mark.svg` | Mark only (top bar, about) |
| `oblivion-icon.svg` | App icon / favicon, square |
| `oblivion-logo-mono.svg` | Single-colour version for print and light backgrounds |
| `oblivion-boot-logo.svg` | Large mark for the boot sequence and Plymouth |

## Wallpapers (`branding/wallpapers`)

Each at 1920×1080 and 2560×1440 (JPEG), with thumbnails in `thumbs/`.

| Name | Description |
|---|---|
| `earth-horizon` | Planet limb with cyan atmosphere and a moon (default; also SDDM background) |
| `cyber-grid` | Perspective grid fading into the horizon |
| `digital-city` | Abstract skyline of lit data columns |
| `neural-network` | Node-and-edge mesh with glow |
| `deep-space` | Starfield with soft nebula |

## Backgrounds and textures (`assets/backgrounds`)

`login-background-1920x1080.jpg`, `login-background-2560x1440.jpg`, `tech-grid-tile.png`,
`particles.png`, `network-lines.png`, `data-texture.png`, `holographic-rings.svg`.

## Illustrations (`assets/illustrations`)

`dotted-globe.png` – dotted globe used on the Network screen.

## Icons (`branding/icons`)

61 SVG line icons (24 px grid, 1.6 px stroke): accessibility, ai, apps, bluetooth, check,
chevrons, clock, close, copy, cpu, display, download, export, eye, file, files, folder,
forensics, fullscreen, hash, health, history, home, info, keyboard, lock, map, maximize,
memory, mic, minimize, monitor, network, notifications, palette, paste, pentest, play,
plus, power, process, refresh, report, search, security, send, settings, speaker, star,
stop, storage, temperature, terminal, trash, upload, user, warning, wifi.

## AI core

There is no image file for the AI core. It is drawn live in QML
(`frontend/qml/widgets/AICore.qml` + `components/HolographicRing.qml`) so it can react to
the assistant state and honour reduced motion.

## Boot and login themes

| Path | Content |
|---|---|
| `branding/plymouth/oblivion/` | Plymouth script theme: logo, title, tagline, progress bar, password prompt for encrypted persistence |
| `branding/sddm/oblivion/` | SDDM Qt 6 greeter theme (QML), background, logo, fonts |

## Fonts (`assets/fonts`)

Orbitron, Rajdhani (4 weights), JetBrains Mono, with their SIL Open Font License texts.

## Intentionally empty folders

`assets/animations`, `assets/sounds`, `assets/ui` and `frontend/resources` are kept for
future work. Animations are code (QML), and there are no sound effects yet.
