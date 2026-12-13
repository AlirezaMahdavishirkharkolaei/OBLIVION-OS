# Test Report

Date: 2026-12-13. Commit: see `git log`. Environment: Ubuntu 24.04 cloud container,
4 vCPU, 15 GiB RAM, no GPU (Mesa llvmpipe), no display (Qt `offscreen` platform),
Python 3.13, PySide6 / Qt 6.12.1. See `docs/ENVIRONMENT_AUDIT.md`.

## Summary

| Area | Result |
|---|---|
| Automated tests (`pytest`) | **70 passed, 0 failed** (about 60 s) |
| QML lint (`qmllint` on every QML file) | No syntax errors |
| Every screen rendered at 1366×768 and 1920×1080 | No QML warnings or errors; screenshots checked by eye |
| Shell scripts (`shellcheck -S warning`) | Clean |
| SDDM greeter theme (mocked greeter API) | Loads, calls `sddm.login`, shows failure text |
| Live ISO build | **Built** on GitHub Actions (Debian 13 container, live-build 20250505): 1.6 GB `oblivion-os-20261213-amd64.iso`, release `iso-20261213-3` |
| Live ISO checks | `verify-live-image.sh`: 0 failures (boot files, EFI loader, persistence option, app, themes, session, SDDM, Plasma, nmap, PySide6 in the root filesystem) |
| Live ISO boot test | **QEMU/KVM boot reached `sddm.service`** (kernel + initrd booted directly, not through the GRUB menu). The on-screen result and real hardware are not yet checked |
| Plymouth theme | Syntax written to the Plymouth script API; **not rendered** (needs a booted system) |

## Automated tests (tests/)

| File | Tests | What is checked |
|---|---|---|
| `test_config_db.py` | 5 | Defaults + overrides; unknown keys and wrong types refused; config file mode 0600; corrupt user config falls back; SQLite round trip |
| `test_monitoring_network.py` | 7 | Live sampler returns real psutil values; simulation is labelled; health score rules; processes/hardware; interfaces; discovery refuses public and oversized networks; nmap XML parsing |
| `test_security.py` | 18 | Target/port/URL validation; scans need full authorization; scan commands are argv lists; no exploitation profiles; report rendering; privilege wrappers refused; posture check shape |
| `test_ai.py` | 15 | Request classification (5 categories + disallowed); only info/read-only auto-answered; privileged requests become proposals, never execution; scan requests route to Pentest; offline answers use real data; provider failure falls back offline; secret storage outside config |
| `test_files_forensics.py` | 6 | File ops limited to writable roots; freedesktop Trash; hashes equal hashlib; forensic reads leave mtime/atime unchanged; metadata and timeline |
| `test_terminal_auth_apps.py` | 5 | Real shell in a PTY, independent sessions, Ctrl+C, exit detection; PAM rejects a wrong password; `.desktop` parsing |
| `test_qt_bridges.py` | 6 | Bridges through Qt: terminal runs a real shell; AI replies asynchronously; pentest refuses without authorization; **real authorized `nmap -sn` scan of 127.0.0.1** and report export; security audit logs an event; monitor history |
| `test_ui_smoke.py` | 3 | Full app in screenshot mode at 1366×768 and 1920×1080: boot, lock and all 11 screens render, no QML warnings, every screenshot > 20 KB; `qmllint` |
| `test_sddm_theme.py` | 1 | Greeter loads with mocked `sddm`/`userModel`/`sessionModel`, login is called with the typed credentials, failure is shown |
| `test_live_build.py` | 4 | Scripts executable and parse; shellcheck clean; package lists contain the runtime; `verify-live-image.sh` accepts a correctly built synthetic ISO and rejects one with a missing component |

Run them with:

```bash
QT_QPA_PLATFORM=offscreen .venv/bin/python -m pytest -q
```

## Manual verification

- Ran the application with live data and reviewed screenshots of every screen
  (`docs/screenshots/`): desktop, terminal, files, network, security, pentest, forensics,
  monitor, assistant, apps, settings, boot sequence, lock screen, SDDM greeter.
- Typed into the embedded terminal (`echo hello-$((6*7))` → `hello-42`), opened and closed tabs,
  restarted an exited shell with Enter.
- Assistant: asked for system status, network gateway, an explanation of `ls -la`, "install nmap"
  (proposal with confirmation, not executed), "scan 192.168.1.10" (routed to Pentest), and a
  malware request (refused).
- Pre-flight `scripts/check-build.sh` on this host: correctly reports the blocked mirror and
  the non-Debian host.
- Resource use: about 150 MB RSS and ~25% of one core with software rendering and animations on.

## Issues found and fixed during testing

Layout collapse in several screens at 1366×768; `state` property clash in two components;
unreliable `Instantiator` in the holographic ring; empty-icon URL errors; recursive layout in
Network and Forensics; terminal restart key never reaching the handler; tool launcher overflow
on the Pentest screen; terminal defaulting to `/bin/sh`; "install nmap" mis-classified as
security testing; shutdown-only QML "of null" messages; forkpty warning in a threaded process;
SDDM session box using the native style. All fixed and covered by the tests above.

## Not tested

- Booting through the GRUB/isolinux menu (UEFI/BIOS), Secure Boot, persistence and encrypted persistence, the autologin into the OBLIVION session, and real USB hardware.
- Running on real hardware with a GPU, Wi-Fi, Bluetooth or temperature sensors.
- KDE Plasma integration (Plasma is not installed in the container).
- Remote AI providers against a live endpoint (only the failure fallback is tested).
- Wireshark, nikto and other GUI tools launching (not installed here).
