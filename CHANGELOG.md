# Changelog

## Unreleased

### Changed
- Live USB boots straight to the command center with no login screen: getty logs the live user
  in on tty1 and `startx` opens the OBLIVION session. SDDM is switched off in the live image
  (its autologin did not take effect and the greeter asked for a username and password).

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
