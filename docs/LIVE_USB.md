# Building the Live ISO and preparing a USB drive

> **Status:** the live-build configuration and scripts are written and statically tested,
> but **no ISO has been built or booted yet**. The development container could not reach
> the Debian mirrors and has no KVM. Treat the first build as a test build.

## 1. Build host

- Debian 13 "trixie" (a VM is fine), amd64, root via sudo
- 20 GiB free disk, 4 GiB RAM, internet access to a Debian mirror
- Packages: `sudo apt install live-build debootstrap xorriso squashfs-tools rsync curl qemu-system-x86 socat`

## 2. Check, build, verify

```bash
scripts/check-build.sh                     # read-only pre-flight checks
scripts/build-live-iso.sh                  # about 30–60 min; output in dist/
scripts/verify-live-image.sh dist/oblivion-os-YYYYMMDD-amd64.iso          # structure + contents
scripts/verify-live-image.sh dist/oblivion-os-YYYYMMDD-amd64.iso --boot   # + QEMU boot to SDDM
```

`MIRROR=http://your.mirror/debian/ scripts/build-live-iso.sh` uses another mirror.
`scripts/build-live-iso.sh --clean` starts from scratch.

The boot test boots the image's own kernel and initrd in QEMU with a serial console,
waits for the automatic login on tty1 (`getty@tty1.service`), then saves a screenshot (`oblivion-boot.ppm`) and the serial log.
It uses a throwaway VM and writes nothing to any disk.

## 3. What is in the image

- Debian 13 base, KDE Plasma (minimal), SDDM, Plymouth, NetworkManager, firmware
- OBLIVION command center in `/opt/oblivion-os`, launcher `/usr/bin/oblivion`
- No login screen: the live user `user` is logged in automatically on tty1 and `startx` opens the
  "OBLIVION Command Center" session (KWin + fullscreen shell). SDDM is installed but switched off
  in the live image. If the session closes, run `startx /usr/bin/oblivion-session` on tty1.
  The live user's password (lock screen, `sudo` prompts) is still `live`
- OBLIVION SDDM and Plymouth themes, wallpapers in `/usr/share/wallpapers/OBLIVION`
- Tools from Debian (nikto comes from the non-free area): nmap, Wireshark/tshark, nikto, tcpdump, lynis, sleuthkit, testdisk,
  binwalk, yara, hashdeep, exiftool, ufw (enabled, deny incoming), cryptsetup
- Not included (not in Debian main): Burp Suite, OWASP ZAP, Metasploit. The UI shows them as
  "not installed".

Live user: `user`. live-config's default password for that account is `live`; change it
with `passwd` if the machine is on an untrusted network.

## 4. Write the ISO to a USB drive

**This erases the whole USB drive.** OBLIVION's scripts never do this for you.

1. Plug in the drive and find its name **carefully**:
   ```bash
   lsblk -o NAME,SIZE,MODEL,TRAN,MOUNTPOINTS
   ```
   Pick the device whose size, model and `usb` transport match your stick (for example
   `/dev/sdX`). Never pick the disk your system runs from.
2. Unmount its partitions: `sudo umount /dev/sdX?*`
3. Write and flush:
   ```bash
   sudo dd if=dist/oblivion-os-YYYYMMDD-amd64.iso of=/dev/sdX bs=4M status=progress oflag=sync
   sync
   ```
Graphical alternatives: GNOME Disks ("Restore Disk Image"), balenaEtcher, Rufus (DD mode) on Windows.

## 5. Persistence (keep files and settings between boots)

The boot menu already contains `persistence`, so the system will use a partition labelled
`persistence` if it finds one.

```bash
# after writing the ISO, with the stick still at /dev/sdX:
sudo parted /dev/sdX --script mkpart primary ext4 <END_OF_ISO>MiB 100%
#   (use `sudo parted /dev/sdX unit MiB print` to see where the ISO ends)
sudo mkfs.ext4 -L persistence /dev/sdX3          # use the new partition number
sudo mount /dev/sdX3 /mnt && echo "/ union" | sudo tee /mnt/persistence.conf && sudo umount /mnt
```

### Encrypted persistence

The boot line also contains `persistence-encryption=luks,none`, so a LUKS partition works too.
Plymouth shows the OBLIVION password prompt at boot.

```bash
sudo cryptsetup luksFormat /dev/sdX3
sudo cryptsetup open /dev/sdX3 oblivion-persist
sudo mkfs.ext4 -L persistence /dev/mapper/oblivion-persist
sudo mount /dev/mapper/oblivion-persist /mnt && echo "/ union" | sudo tee /mnt/persistence.conf
sudo umount /mnt && sudo cryptsetup close oblivion-persist
```

Use `/home union` instead of `/ union` to persist only home directories.

## 6. Hardware requirements

| | Minimum | Recommended |
|---|---|---|
| CPU | 64-bit x86, 2 cores | 4 cores |
| RAM | 4 GiB (live system runs from RAM) | 8 GiB |
| USB | 8 GiB stick | 16 GiB+, USB 3 |
| Display | 1366×768 | 1920×1080 or 2560×1440 |
| Graphics | Any; software rendering fallback | OpenGL 3 capable GPU |
| Firmware | UEFI or legacy BIOS | UEFI (Secure Boot depends on Debian's signed shim; not yet tested) |

Measured on the dev container: the command center uses about 150 MB of RAM and about a
quarter of one CPU core with software rendering and all animations on. Reduced motion lowers this.
