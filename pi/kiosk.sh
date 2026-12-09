#!/bin/sh
# Full-screen dashboard on the Pi's touchscreen. Started from ~/.config/labwc/autostart.
# Waits for tools/piserver.py, then keeps Chromium running: if it ever exits, it comes back.
# To leave it, hold the NEXUS logo for 3 seconds; the "Nexus Dashboard" desktop icon starts it again.
URL=http://127.0.0.1:8787/
exec 9>"${XDG_RUNTIME_DIR:-/tmp}/nexus-kiosk.lock"
flock -n 9 || exit 0  # already running
until curl -sf -o /dev/null "$URL"; do sleep 1; done
[ -n "$WAYLAND_DISPLAY" ] && OZONE=--ozone-platform=wayland  # needed when started outside the desktop session, e.g. over SSH
while true; do
  chromium --kiosk "$URL" $OZONE \
    --user-data-dir="$HOME/.config/nexus-kiosk" \
    --autoplay-policy=no-user-gesture-required \
    --no-first-run --noerrdialogs --disable-infobars \
    --disable-session-crashed-bubble --hide-crash-restore-bubble \
    --disable-features=Translate --disable-pinch --overscroll-history-navigation=0 \
    --password-store=basic
  sleep 3
done
