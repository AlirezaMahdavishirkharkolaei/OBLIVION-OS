# Known Limitations

## Not yet proven

1. **The live ISO is built and boots to the automatic login in QEMU, but has not been tried on a real USB
   stick or real hardware.** It is built by `.github/workflows/build-iso.yml`. The QEMU test boots
   the kernel directly, so the GRUB/isolinux menu and the start of the OBLIVION session after the automatic login
   still need a check on screen.
2. Persistence and LUKS-encrypted persistence are configured on the boot line but untested.
3. Secure Boot has not been tested.
4. The Plymouth theme has not been seen on screen.
5. Package names were checked against Debian 13 package listings, not by an actual install.

## Features with limits

- **Voice input** is not implemented (no offline speech-to-text engine is bundled). The
  microphone button is disabled with an explanation. Voice output uses `espeak-ng` when installed.
- **AI assistant** offline engine is rule-based: intents, real system data and a search of the
  local docs. Free-form answers need a provider (local OpenAI-compatible server such as
  Ollama, or Anthropic) configured in Settings. Request classification is keyword-based.
- **Burp Suite, OWASP ZAP and Metasploit** are not in Debian main and are not in the image.
  The Pentest screen lists them as "not installed" and launches them if the user installs them.
- **Firewall status** may read "unknown" without root, because nftables/ufw state needs privileges.
- **Temperatures, GPU, fan, battery, Wi-Fi** show N/A where the hardware or driver exposes nothing.
- **Bootloader menu** (GRUB/isolinux) uses live-build's default look, not OBLIVION branding.
- **Wayland**: the OBLIVION session uses KWin on X11. Running the app inside a Plasma Wayland
  session works as a normal window/fullscreen app, but the dedicated session is X11.
- **Embedded terminal** is a pyte-based emulator: good for shells and most TUI programs, but
  not a full Konsole replacement (no images, no ligatures, limited mouse reporting). Konsole is
  in the image for heavy use.
- **Sounds and Lottie animations**: none ship; animation is QML code.
- **Translations**: English only.
- **Screen readers**: controls have accessible names, but Orca has not been tested.

## Cosmetic

- At 1366×768 the lock screen's bottom-right status line is slightly clipped.
- CPU and RAM cards on the right panel leave empty space above the sparkline on tall screens.
