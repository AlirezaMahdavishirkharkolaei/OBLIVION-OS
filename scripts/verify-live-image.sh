#!/usr/bin/env bash
# Verify an OBLIVION OS ISO without writing to any device.
#   scripts/verify-live-image.sh IMAGE.iso           static checks (structure, squashfs contents)
#   scripts/verify-live-image.sh IMAGE.iso --boot    also boot it in QEMU and watch for the login manager
set -uo pipefail
ISO="${1:-}"; MODE="${2:-}"
[ -f "$ISO" ] || { echo "usage: $0 IMAGE.iso [--boot]"; exit 2; }
fail=0
ok()  { printf '  [ OK ] %s\n' "$*"; }
bad() { printf '  [FAIL] %s\n' "$*"; fail=$((fail+1)); }
TMP="$(mktemp -d)"; trap 'rm -rf "$TMP"' EXIT

echo "== Image"
size=$(stat -c %s "$ISO"); ok "size $((size/1048576)) MiB"
[ -f "$ISO.sha256" ] && (cd "$(dirname "$ISO")" && sha256sum -c "$(basename "$ISO").sha256" >/dev/null) && ok "checksum matches" || echo "  [ -- ] no .sha256 next to image"
command -v xorriso >/dev/null || { bad "xorriso missing"; exit 1; }
listing="$TMP/files.txt"
xorriso -indev "$ISO" -find / -type f 2>/dev/null > "$listing"
for p in /live/vmlinuz /live/initrd.img /live/filesystem.squashfs /boot/grub/grub.cfg /EFI/boot/bootx64.efi; do
  grep -qi "'$p'\|^$p\$" "$listing" && ok "$p" || bad "$p not found"
done
xorriso -osirrox on -indev "$ISO" -extract /boot/grub/grub.cfg "$TMP/grub.cfg" >/dev/null 2>&1
grep -q 'persistence' "$TMP/grub.cfg" 2>/dev/null && ok "persistence boot option present" || bad "no persistence boot option in grub.cfg"

echo "== Root filesystem"
xorriso -osirrox on -indev "$ISO" -extract /live/filesystem.squashfs "$TMP/fs.squashfs" >/dev/null 2>&1
if command -v unsquashfs >/dev/null && [ -f "$TMP/fs.squashfs" ]; then
  unsquashfs -l "$TMP/fs.squashfs" > "$TMP/fs.txt" 2>/dev/null
  for p in /opt/oblivion-os/backend/app.py /opt/oblivion-os/frontend/qml/main.qml /usr/bin/oblivion \
           /usr/bin/oblivion-session /usr/share/xsessions/oblivion.desktop \
           /usr/share/sddm/themes/oblivion/Main.qml /usr/share/plymouth/themes/oblivion/oblivion.script \
           /etc/sddm.conf.d/oblivion.conf /usr/bin/sddm /usr/bin/startplasma-x11 /usr/bin/nmap \
           /usr/lib/live/config/0086-oblivion-autologin /usr/lib/python3/dist-packages/vosk/libvosk.so \
           /usr/share/oblivion-os/voice/en/conf/mfcc.conf /usr/share/oblivion-os/voice/fa/conf/mfcc.conf \
           /usr/bin/espeak-ng /usr/bin/arecord; do
    grep -q "squashfs-root$p\$" "$TMP/fs.txt" && ok "$p" || bad "$p missing from root filesystem"
  done
  grep -q 'squashfs-root/usr/lib/python3/dist-packages/PySide6' "$TMP/fs.txt" && ok "PySide6 installed" || bad "PySide6 missing"
else
  bad "unsquashfs missing or squashfs not extracted"
fi

if [ "$MODE" = "--boot" ]; then
  echo "== QEMU boot test (no devices are written; disk is a throwaway file)"
  command -v qemu-system-x86_64 >/dev/null || { bad "qemu-system-x86_64 missing"; exit 1; }
  accel="tcg"; [ -w /dev/kvm ] && accel="kvm"
  [ "$accel" = tcg ] && echo "  no /dev/kvm: boot will be slow (software emulation)"
  timeout_s="${BOOT_TIMEOUT:-900}"
  log="$TMP/serial.log"
  # Boot the image's own kernel and initrd with a serial console added, the ISO attached as the
  # live medium, and a throwaway overlay. This is the same root filesystem the USB stick boots.
  xorriso -osirrox on -indev "$ISO" -extract /live/vmlinuz "$TMP/vmlinuz" -extract /live/initrd.img "$TMP/initrd.img" >/dev/null 2>&1
  [ -s "$TMP/vmlinuz" ] || { bad "could not extract kernel"; exit 1; }
  timeout "$timeout_s" qemu-system-x86_64 -accel "$accel" -m 4096 -smp 2 -cdrom "$ISO" \
     -kernel "$TMP/vmlinuz" -initrd "$TMP/initrd.img" \
     -append "boot=live components hostname=oblivion username=user console=tty0 console=ttyS0,115200 systemd.journald.forward_to_console=1" \
     -display none -serial file:"$log" -monitor unix:"$TMP/mon.sock",server,nowait -vga virtio -no-reboot &
  qpid=$!
  booted=0
  for _ in $(seq 1 $((timeout_s/10))); do
    sleep 10
    if grep -qE 'Started sddm.service|Started .*Simple Desktop Display Manager' "$log" 2>/dev/null; then
      booted=1; sleep "${SETTLE_SECONDS:-90}"
      # Save what the screen shows (greeter or command center) for a human to look at.
      command -v socat >/dev/null && echo "screendump ${SHOT:-oblivion-boot.ppm}" | socat - UNIX-CONNECT:"$TMP/mon.sock" >/dev/null 2>&1
      break
    fi
    kill -0 $qpid 2>/dev/null || break
  done
  kill $qpid 2>/dev/null; wait $qpid 2>/dev/null
  if [ $booted = 1 ]; then ok "booted to SDDM in QEMU ($accel)"
    if grep -qE 'pam_unix\(sddm-autologin:session\): session opened for user' "$log"; then ok "automatic login (no password prompt)"
    else bad "no automatic login seen in the journal"; fi
    if grep -q 'oblivion-session' "$log"; then ok "OBLIVION Command Center session started"
    else bad "OBLIVION session start not seen in the journal"; fi
  else bad "did not reach SDDM within ${timeout_s}s (serial log tail below)"; tail -20 "$log" 2>/dev/null; fi
  cp "$log" "${SERIAL_LOG:-oblivion-boot-serial.log}" 2>/dev/null || true
fi

echo; echo "Result: $fail failure(s)."
[ "$fail" -eq 0 ]
