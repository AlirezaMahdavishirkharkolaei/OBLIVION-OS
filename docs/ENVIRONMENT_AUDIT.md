# Environment Audit (Phase 1)

Audit date: 2026-12-13. The development machine is a **cloud build container**, not the
target Live USB machine. Everything below describes the development environment only.

| Item | Finding |
|---|---|
| Distribution | Ubuntu 24.04.5 LTS (Noble) container |
| Architecture | x86_64 |
| CPU | 4 vCPUs |
| RAM | 15 GiB, no swap |
| Storage | ~61 GB free |
| Privileges | root inside the container |
| Python | 3.13 (venv at `/opt/obl-venv`) |
| Qt | Qt 6.12.1 via PySide6 6.12.1 from PyPI (includes `qmllint`) |
| psutil | 7.2.2 |
| pyte | installed from PyPI (VT100 emulation for the built-in terminal) |
| KDE Plasma | **Not installed** (headless container; no display) |
| Display | None. UI is tested with `Xvfb` (`xvfb-run`) and `QT_QPA_PLATFORM=offscreen` |
| GPU | None; Qt Quick renders with Mesa llvmpipe (software) |
| Hardware sensors | None exposed (temperatures report N/A, as designed) |
| Image generation | Not available. All artwork is procedural (SVG + QPainter generator scripts) |
| Testing tools | pytest, qmllint, Xvfb, ImageMagick, ffmpeg |
| live-build | 3.0~a57 (Ubuntu package) installed for config validation |
| Debian mirror | **Blocked** by the container's network policy (`deb.debian.org` refused) |
| KVM | **Not available** (`/dev/kvm` missing), so no accelerated VM boot tests |
| Security tools | nmap installed for integration testing; Wireshark/Burp/ZAP/Metasploit absent |

## Consequences

1. The application (Qt/QML + Python) can be fully run and tested here under Xvfb.
2. The Debian Live ISO **cannot be built in this container** because Debian package
   mirrors are unreachable. The build scripts are written and statically checked, and must
   be run on a Debian machine with internet access (see `docs/LIVE_USB.md`).
3. Because no ISO is built here, **no boot test has been performed**. OBLIVION OS must not be
   described as USB-ready until `scripts/build-live-iso.sh` and `scripts/verify-live-image.sh`
   have been run successfully and the image has booted in QEMU/real hardware.
4. Temperatures, GPU and Wi-Fi are unavailable here; the UI shows N/A, which is the
   intended fallback.

## Dependency choices

| Need | Choice | Reason |
|---|---|---|
| UI | Qt 6 QML via PySide6 | Spec requirement; LGPL; Debian 13 ships `python3-pyside6.*` |
| Metrics | psutil | Spec requirement; in Debian (`python3-psutil`) |
| Terminal | Real PTY + pyte | Embeds a real shell in QML; pyte is in Debian (`python3-pyte`) |
| Config | YAML (PyYAML) | Human-editable; `python3-yaml` |
| Storage | SQLite (stdlib) | No server needed |
| Auth | libpam via ctypes | No extra dependency; `libpam0g` is always present |
| AI | stdlib `urllib` | No SDK dependency; offline engine needs nothing |
| TTS | espeak-ng (optional) | Small, offline, in Debian |
| Fonts | Orbitron, Rajdhani, JetBrains Mono (SIL OFL) | Bundled locally in `assets/fonts` |
