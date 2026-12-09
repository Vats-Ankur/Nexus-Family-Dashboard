#!/bin/sh
# Pairs the Pi with the Bluetooth speaker in ~/nexus/bt-speaker.txt from scratch, then connects it.
# Run it, then within 15 minutes put the speaker in pairing mode (Echo: say "Alexa, pair"), or pair
# from the speaker's side (Echo: Alexa app > Devices > the Echo > Bluetooth Devices > Pair a new device).
# Either way works: the Pi pairs as soon as it sees the speaker, and accepts a pairing the speaker starts.
# Progress is written to /tmp/nexus-bt-pair.log; pi/bt-speaker.sh keeps the connection up afterwards.
M=$(cat "$HOME/nexus/bt-speaker.txt" 2>/dev/null)
[ -n "$M" ] || { echo "no address in ~/nexus/bt-speaker.txt"; exit 1; }
paired() { bluetoothctl info "$M" 2>/dev/null | grep -q "Paired: yes"; }
seen() { bluetoothctl info "$M" 2>/dev/null | grep -q "RSSI"; }  # answering the scan = in pairing mode
{
  sleep 2; echo "agent off"; sleep 1
  echo "agent NoInputNoOutput"; sleep 1  # accepts the pairing without a question on screen
  echo "default-agent"
  echo "remove $M"; sleep 2              # forget the old pairing
  echo "pairable on"
  echo "discoverable-timeout 900"
  echo "discoverable on"
  echo "scan on"
  i=0
  while [ $i -lt 180 ] && ! paired; do
    sleep 5
    if seen && ! paired; then echo "pair $M"; sleep 8; fi
    echo "yes"
    i=$((i + 1))
  done
  echo "scan off"
  echo "trust $M"; sleep 2
  echo "connect $M"
  i=0
  while [ $i -lt 6 ]; do sleep 5; echo "yes"; i=$((i + 1)); done  # "yes" allows the speaker's audio connection
  echo "discoverable off"; sleep 1
  echo "quit"
} | bluetoothctl > /tmp/nexus-bt-pair.log 2>&1
bluetoothctl info "$M" | grep -E "Paired|Connected"
