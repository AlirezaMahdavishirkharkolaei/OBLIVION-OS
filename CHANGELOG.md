# Changelog

## 0.3.1 – 2026-12-15

### Fixed
- Microphone and audio now work in the live session: the full PipeWire stack
  (pipewire, pipewire-pulse, pipewire-alsa, wireplumber, pavucontrol) is installed and
  enabled, and the live user is in the `audio` group. (Recommends are disabled in the
  build, so these were previously missing.)
- Wi-Fi, wired networking, Bluetooth, webcam and removable storage work out of the box:
  NetworkManager + wpasupplicant + modemmanager, device firmware (iwlwifi, realtek, atheros,
  brcm80211, SOF audio), BlueZ + Blueman, v4l-utils + Kamoso, udisks2/gvfs + NTFS/exFAT/FAT.
  The live user is added to the audio, video, netdev, bluetooth, input, render, scanner and lp groups.

### Added
- Natural, offline text-to-speech with **Piper** (neural): a US English voice and a Persian
  voice ship on the ISO; espeak-ng stays as the fallback. Much more fluent than before.
- Voice visual feedback: a live microphone-level equaliser while listening, an animated
  "speaking" state, and the AI core reacts to both.
- More Kali-style tools: **Sherlock** (username OSINT), masscan, theHarvester, enum4linux,
  medusa, ncrack, crunch, cewl, hashid, wordlists, netdiscover, dnsenum, dmitry, onesixtyone,
  nbtscan — alongside the existing Hydra, John and Hashcat.


## 0.3.0 – 2026-12-13

### Changed
- The project is now called **NYXOR** (was OBLIVION OS) in every logo, screen, theme, package, path and document.
  New mark: two crossed blades forming the X.

### Added
- Local language model, fully offline: llama.cpp `llama-server` (CPU, all x86-64 variants) with
  Qwen3-4B-Instruct-2507 (Q4_K_M, about 2.5 GB, Apache-2.0) stored on the ISO. Starts on first use,
  listens on 127.0.0.1 only. Needs about 8 GB RAM. Online APIs remain optional in Settings.
- Risk Analysis screen: structured parsing of Nmap XML, Nikto, Suricata EVE, pcap (TShark) and the
  systemd journal; offline NVD CVE database (all years) with version matching; ranked findings with
  defensive recommendations; executive summary; HTML and PDF reports.
- Questions about results by text or voice, in English or Persian ("what is the most dangerous issue?").
  The assistant only analyses and suggests; scans and system changes still need confirmation.
- Wi-Fi & router auditing in the Red Team section: a passive, rootless survey of nearby networks
  (encryption WPA3/WPA2/WPA/WEP/open, band, channel, signal); open/WEP/legacy networks become ranked
  findings with remediation; a shortcut to scan the router's IP for CVEs. Active tools (Wash, Wifite,
  Reaver, Bully, Aircrack-ng) stay operator-driven behind the authorization gate and need a
  monitor-mode adapter, noted in the UI.
- Release delivery: the ISO is one downloadable file (no parts to join).


## 0.2.0 – 2026-12-13

### Added
- Boots straight into the NYXOR session with no username or password (live-config component
  `0086-nyxor-autologin`; KDE screen locker disabled in the live session; boot option `noautologin` restores the login screen).
- Offline voice conversation with the assistant: Vosk speech recognition (English and Persian models
  in the image), espeak-ng speech output, conversation mode (answer aloud, then listen again).
- Persian understanding and Persian answers in the offline assistant, with the same safety rules.
- Blue-team toolkit in the Security Center: Lynis audit, ClamAV and YARA scans (with starter rules),
  Suricata and TShark capture analysis, and rkhunter / chkrootkit / AIDE / auditd / Fail2ban via the terminal.
- Red-team tools grouped by category in Penetration Testing, new gated profiles (WhatWeb, sslscan,
  testssl.sh, Gobuster, DNSRecon) and an authorization confirmation before opening any tool.
- CI: test workflow with real speech-recognition tests.

## 0.1.0 – 2026-12-13

First development release. Command center complete and tested; live ISO not yet built.

### Added
- Command center desktop: top bar, navigation with 10 applications, procedural AI core,
  live monitor panel, multi-tab real terminal (PTY + pyte), quick actions, dock, notifications, power menu.
- Screens: Terminal, File System, Network Operations, Security Center, Penetration Testing,
  Digital Forensics, System Monitor, AI Assistant, Applications, Settings.
- Boot sequence with real startup checks; PAM lock screen.
- Backend: psutil monitoring with N/A fallbacks and labelled simulation mode; network info and
  private-subnet discovery; security posture checks; authorization-gated scan profiles and reports;
  read-only forensics; safe file operations with freedesktop Trash; `.desktop` application launcher;
  YAML config; SQLite event store; rotating logs.
- AI assistant: safety classifier, offline engine with real data and docs search, optional
  OpenAI-compatible and Anthropic providers, espeak-ng speech output.
- Branding: logos, 61 icons, 5 wallpapers in two resolutions, backgrounds, fonts.
- SDDM greeter theme, Plymouth theme, X session, launchers, install scripts.
- Debian 13 live-build configuration with persistence and LUKS persistence boot options;
  `check-build.sh`, `build-live-iso.sh`, `verify-live-image.sh` (static + QEMU boot test).
- 70 automated tests; documentation set.
