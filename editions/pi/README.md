# NEXUS · Raspberry Pi edition

A Raspberry Pi with a touchscreen, running the dashboard full screen from its own local server. It shows everything the tablet edition does and adds the things a small computer can do:

- **Festival and weather footage:** stock clips behind the day panel, rain and snow over the main screen.
- **Nest doorbell:** a press brings the live video and sound to the screen, with a chime and a spoken line.
- **Aarti button** on Janmashtami, Diwali and Navratri, playing your own recordings.
- **Private calendars:** any `.ics` file dropped into `calendars/`.
- **Works through outages:** every good answer is cached, so a failed fetch shows the last good copy.

Tested on a Raspberry Pi 5 with an 800×480 DSI touchscreen, Raspberry Pi OS (labwc desktop) and Chromium. For an old Android tablet instead, see the [Android tablet edition](../tablet/README.md).

**In this folder**

| File | What it is |
|---|---|
| `piserver.py` | The local server: the page, settings, recordings and footage from this machine, calendar events from the Apps Script feed, weather from Open-Meteo. |
| `kiosk.sh`, `nexus.desktop` | Chromium full screen, restarted if it ever exits; a desktop icon to start it again. |
| `nexus.service` | systemd unit that keeps `piserver.py` running. |
| `get_media.py` | Downloads and prepares the stock footage into `media/` (needs ffmpeg). |
| `make_doorbell_voice.py` | Makes the spoken doorbell line with the Piper voice library. |
| `nest.py`, `nest_auth.py`, `nest.example.json` | The Nest doorbell: settings, one-time Google sign-in, event watcher. |
| `bt-pair.sh`, `bt-speaker.sh` | Pair a Bluetooth speaker and keep it connected. |

The dashboard itself is shared with the tablet edition: [`core/dashboard.html`](../../core/dashboard.html).

---

## 1. The calendar feed

The Pi reads calendar events from the same Apps Script web app the tablet edition uses. Follow sections 1 to 3 of the [tablet guide](../tablet/README.md) (configure and build, Google Apps Script, calendars) on your PC. You end up with a deployed web app, its `/exec` address, and `access-key.txt`.

## 2. Copy the project to the Pi

The service file expects the project at `/home/pie/nexus` and a user called `pie`; change both in `nexus.service` and `nexus.desktop` if yours differ.

```bash
git clone <this repo> ~/nexus
```

Then add the private files, none of which are in git:

| File | Contents |
|---|---|
| `~/nexus/core/config.local.json` | Your settings (the same file the tablet build uses). |
| `~/nexus/access-key.txt` | The family access key from the build. |
| `~/nexus/exec-url.txt` | The web app's `/exec` address, on one line. |

## 3. Start the server

```bash
sudo cp ~/nexus/editions/pi/nexus.service /etc/systemd/system/
sudo systemctl enable --now nexus
curl -s http://127.0.0.1:8787/ | head -c 100        # should print the start of the page
```

## 4. Full screen on boot

Add the kiosk to the desktop's autostart, and optionally put the icon on the desktop:

```bash
echo '/home/pie/nexus/editions/pi/kiosk.sh &' >> ~/.config/labwc/autostart
cp ~/nexus/editions/pi/nexus.desktop ~/Desktop/
```

Hold the **NEXUS logo** for 3 seconds to leave the dashboard; the desktop icon starts it again.

## 5. Optional extras

**Festival and weather footage.** On a PC or the Pi, with ffmpeg installed:

```bash
python editions/pi/get_media.py        # → media/*.mp4, about 70 MB
```

The clips come from Pixabay and Wikimedia Commons; their licences don't allow passing the files on, so each machine downloads its own. If you build them on a PC, copy `media/` to `~/nexus/media/`. `"effects": false` in the config turns the footage off.

**Aarti recordings.** Save your own as `core/audio/aarti-krishna.mp3`, `aarti-lakshmi.mp3` and `aarti-durga.mp3`. A button appears in the day panel only when its recording is there.

**Doorbell voice.** `python editions/pi/make_doorbell_voice.py` writes `core/audio/doorbell.mp3`, spoken after the chime. Any recording saved under that name works.

**Nest doorbell.** Copy `nest.example.json` to `~/nexus/nest.json` and fill in your Device Access project, OAuth client and Pub/Sub subscription, then sign in once, in a terminal on the Pi:

```bash
python3 ~/nexus/editions/pi/nest_auth.py
```

It is listen-only: Google's API has no way to talk back.

**Extra calendars.** Drop any `.ics` file into `~/nexus/calendars/`; the file name becomes the calendar's name. It shows within a minute.

**Bluetooth speaker.** Put the speaker's address on one line in `~/nexus/bt-speaker.txt`, run `editions/pi/bt-pair.sh` once, and add `editions/pi/bt-speaker.sh &` to the autostart to keep it connected.

## 6. Updating

```bash
cd ~/nexus && git pull
sudo systemctl restart nexus        # for server changes
pkill -x chromium                   # reloads the page; the kiosk brings it straight back
```

The page also reloads itself every night at 03:30.

## 7. Troubleshooting

| Symptom | Cause and fix |
|---|---|
| The desktop stays, the dashboard never opens | The kiosk waits for the server, and the server isn't running: `systemctl status nexus`, then `journalctl -u nexus -n 30`. |
| Dashboard shows, but no events | `exec-url.txt` or `access-key.txt` is missing or wrong. Tap **LIVE** for the exact error. |
| No footage on festival days | `media/` is empty, or `"effects": false` is set. |
| No aarti button | The recording isn't in `core/audio/` under the exact name. |
| Doorbell does nothing | `nest.json` is missing, or the sign-in has expired: run `nest_auth.py` again. |
