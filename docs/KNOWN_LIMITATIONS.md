# Known Limitations

## Not yet proven

1. **The live ISO is built and boots to SDDM in QEMU, but has not been tried on a real USB
   stick or real hardware.** It is built by `.github/workflows/build-iso.yml`. The QEMU test boots
   the kernel directly, so the GRUB/isolinux menu and the autologin into the NYXOR session
   still need a check on screen.
2. Persistence and LUKS-encrypted persistence are configured on the boot line but untested.
3. Secure Boot has not been tested.
4. The Plymouth theme has not been seen on screen.
5. Package names were checked against Debian 13 package listings, not by an actual install.

## Features with limits

- **Voice** is fully offline: Vosk small models for English and Persian (speech-to-text) and
  espeak-ng (speech output). Small models trade accuracy for size; noisy rooms and accents reduce
  accuracy. espeak-ng's Persian voice is robotic. Persian answers cover the built-in intents
  (greeting, help, system, network, processes, security, tools, time); other Persian questions get
  a Persian fallback, or a provider answer if one is configured.
- **AI assistant** offline engine is rule-based: intents, real system data and a search of the
  local docs. Free-form answers need a provider (local OpenAI-compatible server such as
  Ollama, or Anthropic) configured in Settings. Request classification is keyword-based.
- **Red-team tools** from Debian are in the image (sqlmap, Hydra, John, Hashcat, Gobuster, ffuf,
  wfuzz, DIRB, WhatWeb, sslscan, testssl.sh, DNSRecon, arp-scan, hping3, Ncat, smbclient,
  ProxyChains, Aircrack-ng). The app only runs fixed recon/configuration profiles itself; the others
  open in the terminal for the operator after an authorization confirmation.
- **Blue-team tools**: ClamAV needs a signature download (`sudo freshclam`, online) before scanning;
  Suricata and Fail2ban are installed but not started at boot; rkhunter, chkrootkit, AIDE and auditd
  need root and are run from the terminal.
- **Burp Suite, OWASP ZAP and Metasploit** are not in Debian main and are not in the image.
  The Pentest screen lists them as "not installed" and launches them if the user installs them.
- **Firewall status** may read "unknown" without root, because nftables/ufw state needs privileges.
- **Temperatures, GPU, fan, battery, Wi-Fi** show N/A where the hardware or driver exposes nothing.
- **Bootloader menu** (GRUB/isolinux) uses live-build's default look, not NYXOR branding.
- **Wayland**: the NYXOR session uses KWin on X11. Running the app inside a Plasma Wayland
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

## Local AI and risk analysis (0.3.0)
- The local model needs about 3.1 GB of free RAM (8 GB total recommended). With less, the assistant
  says why and answers with the built-in rules instead.
- On CPU only, the first answer takes a few seconds to load the model; answers then run at roughly
  5–15 words per second on a modern laptop (hardware dependent; not measured on real USB hardware yet).
- CVE matching is by product and version from service banners. Distributions backport fixes without
  changing version numbers, so a match is "possible", to be confirmed with vendor advisories.
- The CVE database is a snapshot from the ISO build date; it does not update itself offline.
- A 4B model can be wrong. Findings, scores and remediation come from deterministic rules; the model
  explains them and answers questions.

## Wi-Fi / router auditing (0.3.0)
- The passive survey uses NetworkManager and lists only what the built-in adapter hears; it does not
  need monitor mode. WPS-exposure, handshake capture and WPS PIN testing (Wash, Wifite, Reaver, Bully,
  Aircrack-ng) need a monitor-mode-capable USB adapter and are launched by the operator in the terminal.
- These active tools are only for networks you own or are authorized to test; the authorization
  confirmation applies to them as to every other red-team tool. NYXOR ships them but never runs them for you.
- Router CVE checks reuse the Nmap + offline-CVE path against the gateway address; accuracy depends on
  how much the router exposes to a network scan.

## Voice and devices (0.3.1)
- In a virtual machine you must enable audio **input** and allow the VM to use the host
  microphone (VirtualBox: Settings → Audio → Enable Audio Input; also grant the host app mic
  permission). Wi-Fi adapters are usually not passed to a VM, so test Wi-Fi tools on real hardware.
- Piper voices are neural and sound natural but still synthetic; the Persian voice is a community
  voice. If a Piper voice is unavailable at build time, espeak-ng is used for that language.
- Active Wi-Fi attack tools (Reaver/Bully/Wifite/Aircrack) and the webcam need real hardware
  passed through; they do not work against a VM's emulated devices.
