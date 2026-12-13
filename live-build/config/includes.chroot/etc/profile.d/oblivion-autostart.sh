# Start the OBLIVION command center right after the automatic login on tty1,
# so the live system boots straight to the desktop with no login screen.
# Set OBLIVION_NO_GUI=1 to stay in the text console.
if [ -z "${DISPLAY:-}" ] && [ -z "${WAYLAND_DISPLAY:-}" ] && [ -z "${OBLIVION_NO_GUI:-}" ] \
   && [ "$(tty 2>/dev/null)" = /dev/tty1 ] && command -v startx >/dev/null 2>&1; then
    startx /usr/bin/oblivion-session -- -keeptty >"$HOME/.oblivion-xsession.log" 2>&1
    echo "OBLIVION session ended. Run: startx /usr/bin/oblivion-session"
fi
