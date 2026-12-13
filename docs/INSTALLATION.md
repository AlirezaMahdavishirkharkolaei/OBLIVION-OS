# Installation

There are three ways to use NYXOR. Only the first two have been run by the project
so far (see `docs/TEST_REPORT.md`).

## 1. Run the command center from source (any modern Linux)

Requirements: Python 3.11+, a desktop session (X11 or Wayland), OpenGL or software rendering.

```bash
git clone https://github.com/AlirezaMahdavishirkharkolaei/OBLIVION-OS.git
cd OBLIVION-OS
scripts/install-deps.sh --venv        # creates .venv with PySide6, psutil, PyYAML, pyte
scripts/run-dev.sh                    # windowed, live data
scripts/run-dev.sh --simulate         # labelled synthetic data (for demos and screenshots)
scripts/run-dev.sh --size 1366x768    # test the compact layout
```

Qt from PyPI needs a few system libraries. On Debian/Ubuntu:

```bash
sudo apt install libegl1 libgl1 libxkbcommon0 libxkbcommon-x11-0 libxcb-cursor0 \
  libxcb-icccm4 libxcb-keysyms1 libxcb-shape0 libfontconfig1 libdbus-1-3
```

Optional tools the screens use when present: `nmap`, `wireshark`, `nikto`, `espeak-ng`,
`ufw`, `network-manager`. Missing tools are shown as "not installed", never faked.

## 2. Debian 13 with system packages (no pip)

```bash
scripts/install-deps.sh --system      # apt install python3-pyside6.* python3-psutil ... (asks first)
packaging/bin/nyxor --windowed
```

## 3. Install into an existing Debian 13 + KDE Plasma system

```bash
sudo scripts/install.sh
```

This copies the project to `/opt/nyxor`, installs `/usr/bin/nyxor`,
`/usr/bin/nyxor-session`, the application launcher, the "NYXOR Command Center"
X session, and the SDDM and Plymouth themes. It asks before doing anything and never
touches disks or bootloaders. Then:

- choose **NYXOR Command Center** in the SDDM session menu, or run `nyxor` from Plasma;
- optionally enable the themes:
  `sudo cp packaging/sddm.conf.d/nyxor.conf /etc/sddm.conf.d/` (remove the `[Autologin]`
  section on an installed system) and `sudo plymouth-set-default-theme -R nyxor`.

## Command-line options

```
nyxor [--simulate] [--windowed] [--size WxH] [--no-boot] [--lock]
         [--screen NAME] [--screenshots DIR] [--verbose]
```

## Files the application writes

| Path | Content |
|---|---|
| `~/.config/nyxor/config.yaml` | Your settings (only known keys, mode 0600) |
| `~/.config/nyxor/secrets/` | Optional AI API key files (mode 0600) |
| `~/.local/share/nyxor/nyxor.db` | Events, scans, AI history, evidence index |
| `~/.local/share/nyxor/reports/` | Exported scan and case reports |
| `~/.local/state/nyxor/nyxor.log` | Rotating log |

On the live USB these live in RAM unless persistence is enabled.
