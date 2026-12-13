# Next session prompt

You are continuing OBLIVION OS (repo root = this directory). Read `PROJECT_STATUS.md`,
`docs/KNOWN_LIMITATIONS.md` and `docs/TEST_REPORT.md` first.

State: v0.1.0. The Qt/QML command center and Python backend are complete and tested
(`QT_QPA_PLATFORM=offscreen python -m pytest -q` → 70 passed). The Debian 13 live-build
config (`live-build/`) and `scripts/build-live-iso.sh`, `check-build.sh`,
`verify-live-image.sh` are written but have **never been run against a real Debian build**.

Priorities:
1. On a Debian 13 host with mirror access, run the build. Fix package names or hooks that fail.
   Then run `verify-live-image.sh --boot`, look at the saved screenshot, and test persistence and
   LUKS persistence in QEMU with a second virtual disk. Update TEST_REPORT and remove the
   "not USB-ready" warnings only after that passes.
2. Brand the GRUB/isolinux boot menu (live-build `config/bootloaders`).
3. Offline voice input (whisper.cpp or Vosk) behind the existing disabled mic button.
4. Fix the cosmetic issues listed in KNOWN_LIMITATIONS.
5. Real-hardware run: sensors, GPU, Wi-Fi.

Rules that still apply: no JARVIS/Iron Man names or imagery, no humanoid or hooded figures;
never fake metrics (N/A instead); scans only behind the authorization gate; never write to disks
or USB devices without the user's explicit authorization; never claim something works without testing it.
