<p align="center"><img src="branding/logos/oblivion-logo.svg" width="520" alt="OBLIVION OS"></p>

<p align="center"><b>ANALYZE • PROTECT • PREVAIL</b></p>

OBLIVION OS is a cybersecurity command-center environment for a Debian live USB. It is
Debian 13 with KDE Plasma underneath, and a fullscreen Qt 6 / QML **command center** on top
that shows real system data, embeds a real terminal, wraps common security tools behind
safe workflows, and includes an offline-first AI assistant.

> **Status (v0.1.0):** the command center runs and is tested (70 automated tests). The live ISO
> is built automatically on GitHub Actions (see Releases) and boots straight to the command center (no login screen) in QEMU.
> It has not yet been tried on real USB hardware. See [Known limitations](docs/KNOWN_LIMITATIONS.md).

![Command center](docs/screenshots/desktop.jpg)

## Features

- **Command center desktop**: top status bar, navigation, animated procedural AI core,
  live CPU/RAM/disk/network/health panel, multi-tab real terminal, quick actions, dock.
- **10 applications**: Terminal, File System, Network Operations, Security Center,
  Penetration Testing, Digital Forensics, System Monitor, AI Assistant, Applications, Settings.
- **Real data only**: psutil, `/proc`, hwmon, iproute2, NetworkManager, journald. Anything
  unreadable is shown as **N/A**; an explicit, labelled simulation mode exists for demos.
- **No login screen on the live USB**: it logs in automatically and opens the command center.
  Installed systems can use SDDM with the OBLIVION greeter theme; the in-app lock screen uses PAM.
- **Safe security tooling**: posture checks, authorized-only scans with fixed nmap/nikto
  profiles, reports in Markdown/JSON, read-only forensics (hashes, metadata, timelines, log analysis).
- **AI assistant**: offline by default; optional local (Ollama/OpenAI-compatible) or Anthropic
  provider. Never runs privileged commands; proposes them for you to run.
- **Live system**: Plymouth splash, persistence and encrypted persistence options, firewall on by default.
- **Accessibility**: reduced motion, high-contrast theme, UI and font scaling, full keyboard navigation.

## Screenshots

| | |
|---|---|
| ![Terminal](docs/screenshots/terminal.jpg) Terminal | ![Network](docs/screenshots/network.jpg) Network operations |
| ![Security](docs/screenshots/security.jpg) Security center | ![Pentest](docs/screenshots/pentest.jpg) Penetration testing |
| ![Forensics](docs/screenshots/forensics.jpg) Digital forensics | ![Monitor](docs/screenshots/monitor.jpg) System monitor |
| ![Assistant](docs/screenshots/assistant.jpg) AI assistant | ![Settings](docs/screenshots/settings.jpg) Settings |
| ![Boot](docs/screenshots/boot.jpg) Boot sequence | ![SDDM](docs/screenshots/sddm-greeter.jpg) Login (SDDM theme) |

Screenshots are taken from the running application with live data in a VM without sensors
(hence the N/A values).

## Architecture

```
Debian 13 + live-boot ─ Plymouth "oblivion" ─ SDDM "oblivion" greeter (PAM)
   └─ session "OBLIVION Command Center" = KWin + oblivion shell
        frontend/qml  (screens, panels, widgets, components, Theme singleton)
            │  Qt context-property bridges (backend/services)
        backend/  monitoring · networking · security · forensics · files
                  terminal (PTY + pyte) · ai · auth (PAM) · core (config, log, SQLite)
```

Details: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md), design: [docs/DESIGN_SYSTEM.md](docs/DESIGN_SYSTEM.md),
assets: [docs/ASSET_CATALOG.md](docs/ASSET_CATALOG.md).

## Dependencies

Runtime: Python 3.11+, PySide6 (Qt 6 QML, Quick Controls, Shapes, SVG), psutil, PyYAML, pyte,
libpam. Optional: nmap, nikto, Wireshark, espeak-ng, ufw, NetworkManager.
Development: pytest, numpy (asset generation), shellcheck.

## Installation and running

```bash
scripts/install-deps.sh --venv     # or --system on Debian 13 (apt packages)
scripts/run-dev.sh                 # windowed, live data
scripts/run-dev.sh --simulate      # labelled synthetic data
packaging/bin/oblivion             # fullscreen launcher
sudo scripts/install.sh            # install into an existing Debian/KDE system
```

More: [docs/INSTALLATION.md](docs/INSTALLATION.md).

Shortcuts: Ctrl+1…0 switch screens, Ctrl+\` toggle terminal, Ctrl+Shift+T / W new/close
terminal tab, Ctrl+Alt+L lock, F11 fullscreen.

## Development

```bash
QT_QPA_PLATFORM=offscreen .venv/bin/python -m pytest -q          # all tests
.venv/bin/python -m backend.app --screenshots /tmp/shots --size 1366x768   # render every screen
.venv/bin/python scripts/generate_icons.py && .venv/bin/python scripts/generate_assets.py
```

See [CONTRIBUTING.md](CONTRIBUTING.md).

## Building the live ISO

On a Debian 13 host with internet access:

```bash
scripts/check-build.sh
scripts/build-live-iso.sh
scripts/verify-live-image.sh dist/oblivion-os-*.iso --boot
```

## USB deployment

Writing the ISO erases the USB drive. Identify the device with `lsblk`, then
`sudo dd if=dist/oblivion-os-*.iso of=/dev/sdX bs=4M status=progress oflag=sync`.
Persistence and encrypted persistence: [docs/LIVE_USB.md](docs/LIVE_USB.md).

## Troubleshooting

[docs/TROUBLESHOOTING.md](docs/TROUBLESHOOTING.md). Logs are in `~/.local/state/oblivion-os/oblivion.log`.

## Security and responsible use

Use the assessment tools only on systems you own or are authorized to test.
Security model: [docs/SECURITY.md](docs/SECURITY.md). Reporting: [SECURITY.md](SECURITY.md).

## Licence

Code: MIT ([LICENSE](LICENSE)). Fonts: SIL Open Font License (see `assets/fonts`).
OBLIVION OS is an independent project, not affiliated with any film, studio or vendor.
