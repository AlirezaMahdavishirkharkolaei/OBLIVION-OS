#!/usr/bin/env bash
# Verify an NYXOR ISO without writing to any device.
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
model="$(grep -oiE "/nyxor/models/[^']+\.gguf" "$listing" | head -1)"
[ -n "$model" ] && ok "local AI model on the medium: $model" || bad "no local AI model (.gguf) under /nyxor/models"
grep -q 'persistence' "$TMP/grub.cfg" 2>/dev/null && ok "persistence boot option present" || bad "no persistence boot option in grub.cfg"

echo "== Root filesystem"
xorriso -osirrox on -indev "$ISO" -extract /live/filesystem.squashfs "$TMP/fs.squashfs" >/dev/null 2>&1
if command -v unsquashfs >/dev/null && [ -f "$TMP/fs.squashfs" ]; then
  unsquashfs -l "$TMP/fs.squashfs" > "$TMP/fs.txt" 2>/dev/null
  for p in /opt/nyxor/backend/app.py /opt/nyxor/frontend/qml/main.qml /usr/bin/nyxor \
           /usr/bin/nyxor-session /usr/share/xsessions/nyxor.desktop \
           /usr/share/sddm/themes/nyxor/Main.qml /usr/share/plymouth/themes/nyxor/nyxor.script \
           /etc/sddm.conf.d/nyxor.conf /usr/bin/sddm /usr/bin/startplasma-x11 /usr/bin/nmap \
           /usr/lib/live/config/0086-nyxor-autologin /usr/lib/python3/dist-packages/vosk/libvosk.so \
           /usr/share/nyxor/voice/en/conf/mfcc.conf /usr/share/nyxor/voice/fa/conf/mfcc.conf \
           /usr/bin/espeak-ng /usr/bin/arecord /usr/lib/live/config/0030-user-setup /opt/nyxor/llama/bin/llama-server \
           /usr/share/nyxor/cve/nvd.sqlite /opt/nyxor/piper/piper \
           /opt/nyxor/piper/voices/en/en_US-lessac-medium.onnx \
           /usr/sbin/NetworkManager /usr/bin/bluetoothctl /usr/bin/pavucontrol /usr/bin/pw-cli \
           /usr/bin/masscan /usr/bin/hydra; do
    grep -q "squashfs-root$p\$" "$TMP/fs.txt" && ok "$p" || bad "$p missing from root filesystem"
  done
  # Run the bundled llama-server against the bundled model and ask one question.
  if [ "${LLM_TEST:-0}" = 1 ] && [ -n "$model" ]; then
    unsquashfs -q -d "$TMP/llama" "$TMP/fs.squashfs" /opt/nyxor/llama >/dev/null 2>&1
    xorriso -osirrox on -indev "$ISO" -extract "$model" "$TMP/model.gguf" >/dev/null 2>&1
    srv="$TMP/llama/opt/nyxor/llama/bin/llama-server"
    "$srv" -m "$TMP/model.gguf" --host 127.0.0.1 --port 18085 -c 2048 >"$TMP/llama.log" 2>&1 &
    lp=$!
    for _ in $(seq 1 120); do curl -sf http://127.0.0.1:18085/health >/dev/null && break; sleep 2; done
    ans=$(curl -sf -m 300 http://127.0.0.1:18085/v1/chat/completions -H 'Content-Type: application/json' \
      -d '{"messages":[{"role":"user","content":"In one sentence: why is an open Telnet port on a server risky?"}],"max_tokens":80,"temperature":0}' \
      | python3 -c 'import json,sys;print(json.load(sys.stdin)["choices"][0]["message"]["content"].strip())' 2>/dev/null)
    kill $lp 2>/dev/null
    if [ -n "$ans" ]; then ok "local AI model answered: $ans"; else bad "local AI model did not answer"; tail -20 "$TMP/llama.log"; fi
    rm -f "$TMP/model.gguf"
  fi
  # Piper: synthesise a short wav (needs no audio device) to prove the binary + voice work.
  unsquashfs -q -d "$TMP/piper" "$TMP/fs.squashfs" /opt/nyxor/piper >/dev/null 2>&1 || true
  if [ -x "$TMP/piper/opt/nyxor/piper/piper" ]; then
    echo "security testing" | "$TMP/piper/opt/nyxor/piper/piper" \
      --model "$TMP/piper/opt/nyxor/piper/voices/en/en_US-lessac-medium.onnx" \
      --output_file "$TMP/say.wav" >/dev/null 2>&1 || true
    if [ -s "$TMP/say.wav" ]; then ok "Piper voice synthesised speech ($(stat -c %s "$TMP/say.wav") bytes)"; else bad "Piper did not synthesise audio"; fi
  fi
  grep -q 'squashfs-root/usr/lib/python3/dist-packages/PySide6' "$TMP/fs.txt" && ok "PySide6 installed" || bad "PySide6 missing"
  grep -qE 'squashfs-root/opt/nyxor/piper/voices/fa/.*\.onnx$' "$TMP/fs.txt" && ok "Persian Piper voice present" || echo "  [ -- ] no Persian Piper voice (espeak-ng used for Persian)"
  grep -qE 'squashfs-root/usr/(local/)?bin/sherlock$' "$TMP/fs.txt" && ok "Sherlock (OSINT) installed" || echo "  [ -- ] Sherlock not installed (pip tool; optional)"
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
     -append "boot=live components hostname=nyxor username=user console=tty0 console=ttyS0,115200 systemd.journald.forward_to_console=1" \
     -display none -serial file:"$log" -monitor unix:"$TMP/mon.sock",server,nowait -vga virtio -no-reboot &
  qpid=$!
  booted=0
  for _ in $(seq 1 $((timeout_s/10))); do
    sleep 10
    if grep -qE 'Started sddm.service|Started .*Simple Desktop Display Manager' "$log" 2>/dev/null; then
      booted=1; sleep "${SETTLE_SECONDS:-90}"
      # Save what the screen shows (greeter or command center) for a human to look at.
      command -v socat >/dev/null && echo "screendump ${SHOT:-nyxor-boot.ppm}" | socat - UNIX-CONNECT:"$TMP/mon.sock" >/dev/null 2>&1
      break
    fi
    kill -0 $qpid 2>/dev/null || break
  done
  kill $qpid 2>/dev/null; wait $qpid 2>/dev/null
  if [ $booted = 1 ]; then ok "booted to SDDM in QEMU ($accel)"
    if grep -qE 'pam_unix\(sddm-autologin:session\): session opened for user' "$log"; then ok "automatic login (no password prompt)"
    else bad "no automatic login seen in the journal"; fi
    if grep -q 'nyxor-session' "$log"; then ok "NYXOR Command Center session started"
    else bad "NYXOR session start not seen in the journal"; fi
    # Networking must come up automatically (QEMU user-net hands out 10.0.2.x via DHCP).
    if grep -qiE 'dhcp4.*(bound|lease|address 10\.0\.2)|policy: set .* as default|activated.*connection' "$log"; then
      ok "network came up automatically (DHCP lease)"
    else echo "  [ -- ] no automatic network lease seen in the boot log (check NetworkManager)"; fi
  else bad "did not reach SDDM within ${timeout_s}s (serial log tail below)"; tail -20 "$log" 2>/dev/null; fi
  cp "$log" "${SERIAL_LOG:-nyxor-boot-serial.log}" 2>/dev/null || true
fi

echo; echo "Result: $fail failure(s)."
[ "$fail" -eq 0 ]
