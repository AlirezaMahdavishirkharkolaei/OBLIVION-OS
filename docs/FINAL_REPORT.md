# OBLIVION OS – Final Report (v0.1.0)

## A. Completed features

- **Command center** (Qt 6 QML + Python): top status bar, 10-entry navigation, procedural AI
  core, live monitor panel with health score, multi-tab real terminal, quick actions, dock,
  notifications, power menu with confirmation, keyboard shortcuts.
- **Ten applications**: Terminal, File System (safe ops, Trash, search), Network Operations
  (interfaces, gateway, DNS, neighbours, Wi-Fi, opt-in private-subnet discovery, topology),
  Security Center (firewall, ports, SSH, MAC, Secure Boot, kernel hardening, updates, auth events),
  Penetration Testing (tool registry, authorization gate, fixed profiles, history, reports),
  Digital Forensics (read-only hashing, metadata, log analysis, timelines, evidence index, case reports),
  System Monitor (CPU/RAM/disk/network history, processes, sensors, partitions), AI Assistant,
  Applications (installed `.desktop` apps, favourites, recents), Settings (8 sections).
- **Boot and login**: in-app boot sequence with real checks; PAM lock screen; SDDM Qt 6 greeter
  theme; Plymouth theme with encrypted-persistence password prompt; X session.
- **AI assistant**: 5-category safety classifier plus refusals; offline engine using real data and
  local docs; optional OpenAI-compatible (e.g. Ollama) and Anthropic providers with key files
  kept outside config; commands proposed, never executed; espeak-ng speech output.
- **Branding and assets**: logo family, 61 icons, 5 wallpapers in 1920×1080 and 2560×1440,
  backgrounds, OFL fonts; all original and regenerable from scripts.
- **Accessibility and performance**: reduced motion, high-contrast theme, UI/font scaling,
  compact layout for 1366×768, software-rendering fallback.
- **Live build**: Debian 13 live-build config (KDE Plasma minimal, SDDM, Plymouth, tools,
  firewall on, persistence and LUKS persistence boot options) and build / pre-flight / verify scripts.
- **Quality**: 70 automated tests passing, qmllint clean, shellcheck clean, screenshots of every screen.

## B. Features requiring additional work

1. **Build and boot-test the ISO** (blocked here: Debian mirror unreachable, no KVM). Required
   before calling it USB-ready. Persistence, LUKS persistence and Secure Boot also untested.
2. Branded GRUB/isolinux boot menu.
3. Offline voice input.
4. Real-hardware validation (sensors, GPU, Wi-Fi, Bluetooth).
5. Burp Suite / OWASP ZAP / Metasploit are not in Debian main; decide whether to add them from
   upstream sources in a later image.
6. Minor cosmetic items listed in `docs/KNOWN_LIMITATIONS.md`.

## C. Installation instructions

```bash
git clone https://github.com/AlirezaMahdavishirkharkolaei/OBLIVION-OS.git && cd OBLIVION-OS
scripts/install-deps.sh --venv          # any distro (or --system on Debian 13)
sudo scripts/install.sh                 # optional: install into Debian/KDE (/opt/oblivion-os)
```

Details: `docs/INSTALLATION.md`.

## D. How to launch the desktop

- From source: `scripts/run-dev.sh` (windowed) or `packaging/bin/oblivion` (fullscreen).
- Installed: run `oblivion`, or pick **OBLIVION Command Center** in the SDDM session menu.
- Live USB: the live user logs in automatically into the OBLIVION session.
- Options: `--simulate`, `--size 1366x768`, `--no-boot`, `--lock`, `--screen NAME`.

## E. How to build the Live ISO

On Debian 13 with internet access and 20 GiB free:

```bash
sudo apt install live-build debootstrap xorriso squashfs-tools rsync curl qemu-system-x86 socat
scripts/check-build.sh
scripts/build-live-iso.sh
scripts/verify-live-image.sh dist/oblivion-os-*.iso --boot
```

## F. How to prepare a USB drive

Writing erases the drive; the project's scripts never do it for you.
`lsblk -o NAME,SIZE,MODEL,TRAN` → pick the USB stick → `sudo umount /dev/sdX?*` →
`sudo dd if=dist/oblivion-os-*.iso of=/dev/sdX bs=4M status=progress oflag=sync && sync`.
For persistence add a partition labelled `persistence` with `persistence.conf` containing `/ union`
(optionally inside LUKS). Full steps: `docs/LIVE_USB.md`.

## G. Hardware requirements

Minimum: 64-bit x86, 2 cores, 4 GiB RAM, 8 GiB USB stick, 1366×768.
Recommended: 4 cores, 8 GiB RAM, 16 GiB+ USB 3 stick, 1920×1080, OpenGL 3 GPU, UEFI.
The command center itself uses about 150 MB RAM.

## H. Security limitations

- The ISO and its defaults (firewall, live user, autologin) are untested on a booted system.
- The live user has sudo and Debian live's default password `live`; change it on untrusted networks.
- Autologin means anyone with physical access to a running live session has the user's rights.
- The AI request classifier is keyword-based: a safety net, not a guarantee.
- The pentest authorization gate is a workflow control; it cannot verify legal permission.
- Remote AI providers, if enabled, receive questions and a read-only system summary.
- Firewall state may be "unknown" without root.

## I. Next development recommendations

1. Run the ISO build and QEMU boot test on Debian 13; then real-hardware tests on 2–3 laptops.
2. Add an automated CI job (GitHub Actions, Debian container) that runs the tests and builds the ISO.
3. Brand the boot menu; add Secure Boot verification.
4. Package the app as a `.deb` (`oblivion-os`) instead of copying into `/opt` in a hook.
5. Offline speech-to-text; translations (starting with Persian, with RTL layout).
6. Evidence-handling extras: case export with chain-of-custody log, read-only mount helper.
