# Project Status

Last updated: 2026-12-13 · Version 0.1.0

| Phase | Status | Notes |
|---|---|---|
| 1 Environment audit | Done | `docs/ENVIRONMENT_AUDIT.md`, `docs/ARCHITECTURE.md` |
| 2 Design system | Done | `Theme.qml`, 27 components, `docs/DESIGN_SYSTEM.md` |
| 3 Assets | Done | 5 logos, 61 icons, 5 wallpapers × 2 resolutions, backgrounds, fonts; `docs/ASSET_CATALOG.md` |
| 4 Boot and login | Done (app side) | Real boot checks, PAM lock screen, SDDM theme, Plymouth theme. Plymouth not seen on screen yet |
| 5 Command-center desktop | Done | Tested at 1366×768 and 1920×1080 |
| 6 Applications (10) | Done | All screens render with live data |
| 7 System integration | Done | psutil, iproute2, nmcli, journald, PAM, `.desktop` apps, real PTY |
| 8 AI assistant | Done | Offline engine + optional providers; voice input not implemented |
| 9 Animation | Done | Reduced-motion option zeroes durations and stops loops |
| 10 Performance and fallbacks | Done | Software-rendering fallback; ~150 MB RSS |
| 11 Live USB build | **Written, not executed** | Config + scripts statically tested; no ISO built (mirror blocked, no KVM) |
| 12 Testing | Done | 70 tests passing; `docs/TEST_REPORT.md`, `docs/KNOWN_LIMITATIONS.md` |
| 13 Documentation | Done | README and full docs set |
| 14 Final integration | Done | `docs/FINAL_REPORT.md` |

## Blocking item

Build and boot-test the ISO on a Debian 13 machine with internet access:
`scripts/check-build.sh && scripts/build-live-iso.sh && scripts/verify-live-image.sh dist/*.iso --boot`.
Until that passes, OBLIVION OS is not USB-ready.
