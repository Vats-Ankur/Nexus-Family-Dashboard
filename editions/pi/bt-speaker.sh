#!/bin/sh
# Keeps the Pi connected to a Bluetooth speaker. Started from ~/.config/labwc/autostart.
# The speaker's address is the one line in ~/nexus/bt-speaker.txt (pair it once first).
# Once connected, PipeWire makes it the default output by itself.
MAC=$(cat "$HOME/nexus/bt-speaker.txt" 2>/dev/null)
[ -n "$MAC" ] || exit 0
while true; do
  bluetoothctl info "$MAC" | grep -q "Connected: yes" || timeout 20 bluetoothctl connect "$MAC" >/dev/null 2>&1
  sleep 20
done
