# Troubleshooting

| Symptom | Cause and fix |
|---|---|
| `ImportError: libEGL.so.1` (or `libxkbcommon`, `xcb-cursor`) | Qt runtime libraries missing. `sudo apt install libegl1 libgl1 libxkbcommon0 libxkbcommon-x11-0 libxcb-cursor0 libfontconfig1` |
| `qt.qpa.plugin: Could not load the Qt platform plugin "xcb"` | Install `libxcb-cursor0`, or run under Wayland with `QT_QPA_PLATFORM=wayland` |
| Black window / very slow UI in a VM | No GPU acceleration. The launcher switches to `QT_QUICK_BACKEND=software` when `glxinfo` fails; also enable Settings → Accessibility → Reduced motion |
| Temperatures and GPU show **N/A** | No sensor is exposed (common in VMs). This is intentional; install `lm-sensors` on real hardware |
| Firewall shows "unknown" | Reading nftables/ufw state needs root. Run `sudo ufw status` in the terminal |
| Network discovery refuses to start | The notification gives the reason: `nmap` not installed, the subnet is not private, or it has more than 1,024 hosts |
| Lock screen says PAM is unavailable | `libpam.so.0` missing or the `login` PAM service is not configured |
| Lock screen rejects the right password on the live USB | The live user's default password is `live` |
| Terminal shows nothing | Check `terminal.shell` in Settings; the default is your login shell, falling back to `/bin/bash` |
| AI says provider failed and gives an offline answer | Provider unreachable or key missing. Check Settings → AI, the base URL, and that the key file is mode 0600 |
| "Text to speech unavailable" | Install `espeak-ng` |
| Live USB shows a login screen | The image predates automatic login: use `user` / `live`, or rebuild the ISO |
| Live USB stops at a text console | The command center did not start. See `~/.oblivion-xsession.log`, then run `startx /usr/bin/oblivion-session` |
| SDDM shows the default theme | `/etc/sddm.conf.d/oblivion.conf` missing or theme not in `/usr/share/sddm/themes/oblivion` |
| Boot splash missing | `sudo plymouth-set-default-theme -R oblivion`, and `splash` on the kernel command line |
| `check-build.sh`: deb.debian.org not reachable | Network or proxy blocks the mirror; set `MIRROR=` to a reachable Debian mirror |
| live-build fails early on a non-Debian host | Build on Debian 13 (a VM is fine); other distros ship incompatible live-build versions |
| Persistence not used | Partition label must be exactly `persistence` and contain `persistence.conf` |

Logs: `~/.local/state/oblivion-os/oblivion.log`. Start with `--verbose` for more detail.
Reset settings: Settings → System → Reset, or delete `~/.config/oblivion-os/config.yaml`.
