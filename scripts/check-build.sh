#!/usr/bin/env bash
# Pre-flight checks for building the OBLIVION OS live ISO. Read-only: changes nothing.
# Exit code 0 = ready to build, 1 = blocking problems found.
set -uo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
fail=0; warn=0
ok()   { printf '  [ OK ] %s\n' "$*"; }
bad()  { printf '  [FAIL] %s\n' "$*"; fail=$((fail+1)); }
note() { printf '  [WARN] %s\n' "$*"; warn=$((warn+1)); }

echo "== Host"
if grep -qE '^ID=(debian)' /etc/os-release 2>/dev/null; then ok "Debian host ($(. /etc/os-release; echo "$PRETTY_NAME"))"
else note "Host is not Debian; live-build from another distro may produce a broken image. Build inside a Debian 13 VM or container."; fi
[ "$(id -u)" -eq 0 ] && ok "running as root" || note "lb build needs root (build-live-iso.sh uses sudo)"
for t in lb debootstrap xorriso mksquashfs; do
  command -v "$t" >/dev/null && ok "$t found" || bad "$t missing (apt install live-build debootstrap xorriso squashfs-tools)"
done
if command -v lb >/dev/null; then
  v="$(lb --version 2>/dev/null | head -1)"
  case "$v" in 1:2*|202*) ok "live-build $v";; *) note "live-build '$v' - Debian's live-build 1:2024+ is expected";; esac
fi
avail_gb=$(df -Pk "$ROOT" | awk 'NR==2{print int($4/1048576)}')
[ "$avail_gb" -ge 20 ] && ok "free disk ${avail_gb} GiB" || bad "only ${avail_gb} GiB free; need about 20 GiB"
mem_gb=$(awk '/MemTotal/{print int($2/1048576)}' /proc/meminfo)
[ "$mem_gb" -ge 4 ] && ok "RAM ${mem_gb} GiB" || note "RAM ${mem_gb} GiB; 4 GiB+ recommended"

echo "== Network"
if command -v curl >/dev/null; then
  if curl -fsI --max-time 15 http://deb.debian.org/debian/dists/trixie/Release >/dev/null 2>&1; then ok "deb.debian.org reachable"
  else bad "deb.debian.org not reachable (mirror required; set MIRROR=... to use another)"; fi
else note "curl missing; mirror reachability not checked"; fi

echo "== Project"
for f in live-build/auto/config live-build/config/package-lists/oblivion.list.chroot \
         branding/sddm/oblivion/Main.qml branding/plymouth/oblivion/oblivion.plymouth \
         packaging/bin/oblivion packaging/xsessions/oblivion.desktop backend/app.py frontend/qml/main.qml; do
  [ -e "$ROOT/$f" ] && ok "$f" || bad "missing $f"
done
n=$(ls "$ROOT"/branding/wallpapers/*.jpg 2>/dev/null | wc -l)
[ "$n" -ge 5 ] && ok "$n wallpapers" || bad "wallpapers missing (run scripts/generate_assets.py)"
if command -v python3 >/dev/null; then
  python3 -m py_compile "$ROOT"/backend/*.py "$ROOT"/backend/*/*.py && ok "Python sources compile" || bad "Python syntax errors"
fi
for h in "$ROOT"/live-build/config/hooks/normal/*.hook.chroot "$ROOT"/live-build/auto/*; do
  sh -n "$h" && [ -x "$h" ] || bad "hook/script not executable or invalid: ${h#$ROOT/}"
done
ok "hooks syntax-checked"

echo
echo "Result: $fail blocking problem(s), $warn warning(s)."
[ "$fail" -eq 0 ]
