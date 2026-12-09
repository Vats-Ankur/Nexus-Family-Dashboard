<div align="center">

<img src="docs/brand/banner.png" alt="NEXUS Family Command Deck: one always-on screen that keeps the whole family in sync" width="100%">

# NEXUS · Family Command Deck

**A futuristic, always‑on family calendar for an old Android tablet or a Raspberry Pi: week timeline, doctor reminders, live weather,<br>Hindu festivals computed from a built‑in Panchang engine, and Sanskrit mantras that chant on schedule.**

![Platform](https://img.shields.io/badge/runs%20on-Android%20tablet%20%C2%B7%20Raspberry%20Pi-3ee8ff?style=flat-square)
![Backend](https://img.shields.io/badge/backend-Google%20Apps%20Script-a98bff?style=flat-square)
![Hosting](https://img.shields.io/badge/hosting-free-7dff8a?style=flat-square)
![Dependencies](https://img.shields.io/badge/frontend-single%20HTML%20file%2C%20zero%20deps-ffc54d?style=flat-square)
![License](https://img.shields.io/badge/license-MIT-ff6fd0?style=flat-square)

<img src="docs/screenshots/dashboard.png" alt="NEXUS dashboard: reactor clock, 7-day mission timeline, next-priority countdown, weather and a Sanskrit mantra card" width="900">

</div>

---

## Why

An old tablet in a drawer makes a great family hub, but it can't run modern apps, and its outdated certificates break most websites.
NEXUS turns it into a dedicated wall display that just works:
- The whole UI is **one self‑contained HTML file** that renders on Android 6's web view.
- The data comes from a **free Google Apps Script** web app, so the tablet only ever talks to Google.

## ✨ Highlights

| | |
|---|---|
| 🗓️ **7‑day mission timeline** | Every event from your Google Calendars, colour‑coded per person, with daily weather. Tap a day for full details. |
| 🩺 **Priority alerts** | Doctor, dentist and other `!` events get a full‑screen alert with chime 24 h, 3 h and 1 h before, plus a live T‑minus countdown. |
| 🪔 **Panchang engine** | Tithi, lunar month, Adhik Maas and 40+ Hindu festivals, calculated on the device from real Sun and Moon positions for *your* city. No India feed needed. |
| 🇺🇸 **US holidays** | Read from Google's holiday calendar, with an "Upcoming US holiday" countdown card. |
| 🕉️ **Mantras that chant** | Morning and evening Sanskrit mantras with neural‑voice recordings, tanpura drone and bells. Lines light up in sync, and they play on schedule. |
| ☀️ **Morning briefing** | At 7:15 a sunrise card with a chime shows the greeting, weather, today's events and the next priority. Tap the clock to see it any time. |
| 🌦️ **Live weather** | Current conditions, a 7‑day forecast, sunrise/sunset and moon phase (Open‑Meteo, fetched by Google). |
| 🌙 **Night mode** | A warm, ember-toned clock overnight (no blue light) with a sunrise countdown and tomorrow at a glance. It drifts to protect the screen; tap to peek at the full dashboard. |
| 🔄 **Follows the tablet** | Landscape layout when the tablet stands sideways, a dedicated portrait layout when it's upright. Switches instantly on rotation. |
| ⚡ **Fast sync** | Calendar edits appear within about 2 minutes. Tap the logo to sync immediately. |
| 🎲 **Transmission panel** | A rotating card: mantra, quote and message of the day, festival countdowns, fun fact and riddle. |
| 🔒 **Private by design** | Key‑protected web app, settings in your Google account, and no personal data in this repo. |

## 📸 Screens

| Portrait (tablet upright) | Night mode |
|---|---|
| <img src="docs/screenshots/dashboard-portrait.png" alt="Portrait layout: clock, priority and weather on top, the 7-day timeline below" width="420"> | <img src="docs/screenshots/night.png" alt="Night mode: an ember-toned clock with a sunrise arc, beside tomorrow's events and weather"> |
| **Morning briefing** | **Mantra player** |
| <img src="docs/screenshots/briefing.png" alt="Morning briefing card with weather and today's events"> | <img src="docs/screenshots/mantra.png" alt="Gayatri mantra with the current line highlighted"> |
| **Priority alert** | **Day detail** |
| <img src="docs/screenshots/alert.png" alt="Full-screen priority alert with countdown"> | <img src="docs/screenshots/day-detail.png" alt="All events and festivals for one day"> |

<sub>Screenshots use the sample family from <code>core/config.example.json</code>. Regenerate them with <code>python tools/screenshots.py</code>.</sub>

## 🧭 How it works

<img src="docs/architecture.png" alt="Architecture board: the Android tablet talks to a Google Apps Script web app, the Raspberry Pi to its own local server; both show the same dashboard.html and read Google Calendar, Open-Meteo and, on the Pi, the Nest doorbell" width="100%">

Two ways to run it, one interface:

- **Tablet:** the page and its data come from a free Google Apps Script web app.
- **Raspberry Pi:** `editions/pi/piserver.py` serves the page locally, takes only the calendar feed from Apps Script, and adds the doorbell, festival footage and private calendars.

- **Frontend** (`core/dashboard.html`): plain HTML, CSS and JavaScript, no framework, no build step. It renders a 960×600 stage (600×960 when upright), scaled to any screen, and includes:
  - an iCalendar parser with RRULE expansion;
  - the Panchang astronomy (Meeus algorithms, Lahiri ayanamsa);
  - Web Audio chimes and drone, and the mantra player.
- **Backend** (`editions/tablet/Code.template.gs`): a small Apps Script that reads your calendars and proxies the weather and the mantra audio. The tablet's old web view can't reach modern certificates or play Drive links, so everything goes through Google.
- **Access**: deployed as *Anyone*, because kiosk browsers can't do a Google sign‑in. Every page and data call needs the family access key generated at build time.

## 🚀 Choose your edition

One dashboard, two ways to run it. Both show the same screen from the same file, [`core/dashboard.html`](core/dashboard.html).

<table>
<tr>
<th width="50%">📱 Android tablet edition</th>
<th width="50%">🍓 Raspberry Pi edition</th>
</tr>
<tr>
<td valign="top">

An old tablet in a kiosk browser, served by a free Google Apps Script web app.

**You need**
- An Android 6+ tablet with Fully Kiosk Browser
- A Google account
- A PC with Python, for the build

**You get**
- The full dashboard, nothing to host
- Low-power mode for old hardware
- About 30 minutes to set up

**Files:** [`editions/tablet/`](editions/tablet)<br>
**Guide:** **[Tablet setup →](editions/tablet/README.md)**

</td>
<td valign="top">

A Pi with a touchscreen, running the dashboard from its own local server.

**You need**
- A Raspberry Pi with a screen
- The same Google web app, for the calendar feed

**You get**
- Everything in the tablet edition
- Festival and weather footage
- Nest doorbell video on the screen
- Aarti button, private `.ics` calendars
- Keeps showing the last good data through outages

**Files:** [`editions/pi/`](editions/pi)<br>
**Guide:** **[Raspberry Pi setup →](editions/pi/README.md)**

</td>
</tr>
</table>

**Quick start (tablet):**

```bash
git clone <this repo> && cd Nexus-Family-Dashboard
python editions/tablet/build.py                # creates core/config.local.json + access key
# edit core/config.local.json (family, city, calendars), then build again:
python editions/tablet/build.py                # → dist/Code.gs + dist/Index.html
```

1. Paste `dist/Code.gs` and `dist/Index.html` into a new [Apps Script](https://script.google.com) project, run `testSetup`, and **Deploy → Web app**.
2. Open `https://script.google.com/macros/s/…/exec?key=<access-key.txt>` on the tablet, ideally in Fully Kiosk Browser, full screen.

The Pi edition starts from the same web app and adds a local server: see its [guide](editions/pi/README.md).

## ⚙️ Configuration

All settings live in `core/config.local.json` (git‑ignored), shared by both editions. Start from [`core/config.example.json`](core/config.example.json).

| Key | What it does |
|---|---|
| `members` | Name, colour and title keywords per person (`[Maya] Dentist`, `Dev: physical`). |
| `calendars` | Google Calendar IDs to show; `name` is a member (colours the whole calendar) or `Family`. |
| `city`, `units` | Location for weather and the Panchang; `F` or `C`. |
| `importantKeywords` | Words that make an event a priority (doctor, dentist, vaccine…). |
| `reminderMinutes`, `headsUpMinutes` | Alert stages (default 24 h / 3 h / 1 h) and the heads‑up toast. |
| `mantraAudio` | Google Drive share links for the recordings in `core/audio/`. |
| `mantraAutoplay`, `morningBriefing` | Schedule (default 06:30 / 19:00, briefing 07:15). |
| `lite` | `true` stills the moving background and drops the glows for a weak device; `false` keeps them. Left out, devices with 2 GB of memory or less get it by themselves. |
| `effects` | `false` turns the festival and weather footage off. |
| `aarti` | Links to aarti recordings: `{"krishna": "…", "lakshmi": "…", "durga": "…"}`. On the Pi, files in `core/audio/` are found by themselves. |
| `nightMode` | Dim clock window, e.g. `{"start":"22:30","end":"05:30"}`, or `null` to stay bright. |
| `refreshMinutes` | How often the tablet re‑reads the calendars (default 2). The server caches for 1 minute. |

### Event naming

| You type in Google Calendar | The dashboard shows |
|---|---|
| `[Maya] Dentist` or `Maya: Dentist` | Maya's colour, tooth icon, priority alerts |
| `Dev annual physical` | Dev's colour (name found in the title), priority |
| `!Pay electricity bill` | `!` prefix = priority, with alerts |
| `Priya's Birthday` (all‑day, yearly) | cake icon |

## 🪔 The Panchang engine

The dashboard computes the Hindu calendar itself, for your coordinates:
- Sun (Meeus ch. 25) and Moon (table 47.A) positions, with the Lahiri ayanamsa.
- Amanta months, including **Adhik Maas**, plus kshaya and vriddhi tithis.
- Each festival uses its traditional time of observance: sunrise, noon, aparāhna, pradosh, moonrise or midnight. **Bhadra** is avoided for Raksha Bandhan and Holika Dahan.

Checked against India's official 2026–27 dates (computed for New Delhi), it matches:
- Diwali, Holi, Dussehra, Navratri;
- Janmashtami, Ganesh Chaturthi, Raksha Bandhan;
- Maha Shivaratri, Ram Navami, Karva Chauth, Chhath and more.

Outside India some dates fall a day earlier, exactly as on local temple calendars, because the tithi changes at a different local time.

## 🕉️ Mantra recordings

`core/audio/` holds 8 ready‑made recordings: Gayatri, Karāgre, Vakratuṇḍa, Asato Mā, Saha Nāvavatu, Śubhaṁ Karoti, Mahāmṛtyuñjaya and Sarve Bhavantu. Each one is:
- read by a neural female voice;
- mixed with a tanpura drone, temple bells and reverb by [`tools/make_mantras.py`](tools/make_mantras.py);
- paired with per‑line timings (`core/audio/marks.json`), so the text highlights in sync.

You can swap in any real recording (a purchased track, or family members chanting); the player handles both.

## 🎆 Festival footage, aarti and extra calendars (Raspberry Pi)

- **Footage:** opening a festival day plays a stock clip for it: fireworks on New Year and the 4th of July, Ganesha, Lakshmi and Saraswati on Diwali, all nine forms of Durga on Navratri, Santa on Christmas, and so on. Rain and snow fall faintly over the main screen when the weather says so. `python editions/pi/get_media.py` (needs ffmpeg) downloads the clips into `media/`. They are free Pixabay and Wikimedia Commons files whose licences do not allow passing them on, so `media/` is not in this repository. Without it nothing plays.
- **Aarti:** on Janmashtami, Diwali and Navratri the day panel gets a play button for the day's aarti. Save your own recordings as `core/audio/aarti-krishna.mp3`, `aarti-lakshmi.mp3` and `aarti-durga.mp3`; a button shows only when its recording is there.
- **Doorbell voice:** `python editions/pi/make_doorbell_voice.py` writes `core/audio/doorbell.mp3`, spoken after the chime. Any recording saved under that name works.
- **Extra calendars:** every `.ics` file in `calendars/` (a school planner, a club schedule) is added to the feed. The folder is git-ignored.

## 🛠️ Development

```bash
python tools/devserver.py              # local preview with sample events → http://localhost:8787
adb reverse tcp:8787 tcp:8787          # …and on a USB-connected tablet
python editions/tablet/build.py        # rebuild dist/ for Apps Script
python tools/screenshots.py            # regenerate docs/screenshots (needs Chrome/Edge + websocket-client)
python tools/make_mantras.py           # regenerate core/audio/ (needs edge-tts numpy miniaudio lameenc)
```

```
├── core/                       # shared by both editions
│   ├── dashboard.html          # the whole frontend
│   ├── config.example.json     # sample settings (copy → config.local.json)
│   └── audio/                  # mantra MP3s + line timings
├── editions/
│   ├── tablet/                 # Apps Script backend template, build script, setup guide
│   └── pi/                     # local server, kiosk, doorbell, footage, setup guide
├── tools/                      # preview server, screenshots, mantra generator
└── docs/                       # architecture, screenshots, brand
```

> **Apps Script gotcha:** HtmlService strips comments from HTML files with a scanner that also eats `//` inside strings. So the frontend writes URLs as `'https:\/\/…'` and uses a string placeholder (`"__RUNTIME_CONFIG__";`) for config injection.

## 🔐 Security & privacy

- **Kept out of git:** `access-key.txt`, `core/config.local.json` and the generated `dist/`, which contain your key, calendar IDs and Drive links.
- **The web app** refuses the page and every data call without the key. Treat the tablet link like a password.
- **Audio proxy:** the script only proxies Drive files listed in your own `mantraAudio`.
- **Lock‑down:** Android screen pinning plus a screen lock keeps the kiosk in place. See [Tablet guide › Locking it down](editions/tablet/README.md#-locking-it-down).

## 🙏 Acknowledgements

- [Open‑Meteo](https://open-meteo.com): free weather API.
- Jean Meeus, *Astronomical Algorithms*: Sun and Moon positions.
- [Fully Kiosk Browser](https://www.fully-kiosk.com): the kiosk shell on the tablet.
- Microsoft neural voices via [edge‑tts](https://github.com/rany2/edge-tts): the mantra recordings.
- Fonts: Orbitron, Rajdhani and Tiro Devanagari Sanskrit (Google Fonts).

## 📄 License

[MIT](LICENSE)
