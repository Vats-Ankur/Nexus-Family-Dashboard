"""Raspberry Pi server: serves the dashboard locally, with calendar data from the Apps Script JSON feed.

Usage:  python3 editions/pi/piserver.py [port]        then open http://127.0.0.1:8787

The page, settings and mantra recordings come from this folder; weather comes straight from Open-Meteo.
Only the calendar events are fetched from Google:  <exec URL>?key=<access key>&api=data
The exec URL is read from exec-url.txt (or $NEXUS_EXEC_URL), the key from access-key.txt.
Every good answer is saved in cache/, so a failed fetch serves the last good copy.
"""
import json
import os
import subprocess
import sys
import threading
import time
import urllib.parse
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import nest

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "core"
AUDIO = SRC / "audio"
MEDIA = ROOT / "media"  # festival and weather footage, fetched by editions/pi/get_media.py
EXTRA = ROOT / "calendars"  # private .ics files added to the feed
CACHE = ROOT / "cache"
DATA_TTL = 60  # seconds a calendar answer is reused
WEATHER_TTL = 1200
_lock = threading.Lock()
_mem = {}  # name -> (fetched at, text)
_bell = nest.Watcher()  # Nest doorbell events, if nest.json is set up


def read(name: str) -> str:
    f = ROOT / name
    return f.read_text(encoding="utf-8").strip() if f.exists() else ""


def load_config() -> dict:
    local = SRC / "config.local.json"
    cfg = json.loads((local if local.exists() else SRC / "config.example.json").read_text(encoding="utf-8"))
    cfg.pop("calendars", None)
    cfg["source"] = "Raspberry Pi"
    cfg["kiosk"] = True  # hold the logo for 3 seconds to close the dashboard
    cfg["doorbell"] = nest.settings()  # None without a doorbell: the page then never asks about it
    if cfg["doorbell"] and (AUDIO / "doorbell.mp3").exists():
        cfg["doorbell"]["voice"] = "audio/doorbell.mp3"  # spoken after the chime
    marks = AUDIO / "marks.json"
    if marks.exists():
        cfg["mantraMarks"] = json.loads(marks.read_text(encoding="utf-8"))
    for mid in cfg.get("mantraAudio", {}):  # the recordings are on the Pi: no Drive round trip
        if (AUDIO / f"{mid}.mp3").exists():
            cfg["mantraAudio"][mid] = f"audio/{mid}.mp3"
    # x.mp4 is light on black, laid over the screen; x.scene.mp4 is a full picture behind the day panel
    cfg["media"] = {f.name.split(".")[0]: {"src": f"media/{f.name}", "scene": f.name.endswith(".scene.mp4")} for f in sorted(MEDIA.glob("*.mp4"))}
    for name in ("krishna", "lakshmi", "durga"):  # aarti recordings: each one present gets a play button on its festival day
        if (AUDIO / f"aarti-{name}.mp3").exists():
            cfg.setdefault("aarti", {})[name] = f"audio/aarti-{name}.mp3"
    return cfg


def http_get(url: str) -> str:
    req = urllib.request.Request(url, headers={"user-agent": "nexus-dashboard"})
    with urllib.request.urlopen(req, timeout=40) as r:
        return r.read().decode("utf-8", "replace")


def cached(name: str, ttl: int, fetch, force=False):
    """Fresh text if possible, else the last good copy. Returns (text, error): text is None only if there never was one."""
    with _lock:
        hit = _mem.get(name)
        if hit and not force and time.time() - hit[0] < ttl:
            return hit[1], None
        f = CACHE / f"{name}.json"
        try:
            text = fetch()
            json.loads(text)  # an HTML error page is not an answer
            _mem[name] = (time.time(), text)
            CACHE.mkdir(exist_ok=True)
            tmp = f.with_suffix(".tmp")
            tmp.write_text(text, encoding="utf-8")
            tmp.replace(f)
            return text, None
        except Exception as e:
            err = f"{type(e).__name__}: {e}"[:200]
            print(f"{name}: {err}", flush=True)
            if hit:
                return hit[1], err
            return (f.read_text(encoding="utf-8") if f.exists() else None), err


def fetch_data(force: bool) -> str:
    url = os.environ.get("NEXUS_EXEC_URL") or read("exec-url.txt")
    if not url:
        raise RuntimeError("no Apps Script URL: put the /exec link in exec-url.txt")
    q = {"key": read("access-key.txt"), "api": "data"}
    if force:
        q["force"] = "1"
    text = http_get(url.split("?")[0] + "?" + urllib.parse.urlencode(q))
    d = json.loads(text)
    if "calendars" not in d:
        raise RuntimeError(d.get("error") or "unexpected answer from Apps Script")
    return text


def with_local_calendars(text: str) -> str:
    """Add the .ics files kept in calendars/ (a school planner, a club schedule) to the feed; the file name is the calendar's name."""
    files = sorted(EXTRA.glob("*.ics")) if EXTRA.is_dir() else []
    if not files:
        return text
    d = json.loads(text)
    for f in files:
        try:
            d["calendars"].append({"name": f.stem, "ok": True, "ics": f.read_text(encoding="utf-8-sig")})
        except OSError as e:
            d["calendars"].append({"name": f.stem, "ok": False, "error": str(e)})
    return json.dumps(d, ensure_ascii=False)


def fetch_weather(lat: float, lon: float, unit: str) -> str:
    url = (f"https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lon}"
           "&current=temperature_2m,apparent_temperature,relative_humidity_2m,weather_code,is_day,wind_speed_10m"
           "&daily=weather_code,temperature_2m_max,temperature_2m_min,sunrise,sunset,precipitation_probability_max,uv_index_max"
           "&timezone=auto&forecast_days=8")
    if unit == "F":
        url += "&temperature_unit=fahrenheit&wind_speed_unit=mph"
    return http_get(url)


class H(BaseHTTPRequestHandler):
    def send(self, body, ctype, code=200):
        b = body if isinstance(body, bytes) else body.encode("utf-8")
        self.send_response(code)
        self.send_header("content-type", ctype)
        self.send_header("cache-control", "no-store")
        self.send_header("content-length", str(len(b)))
        self.end_headers()
        try:
            self.wfile.write(b)
        except (BrokenPipeError, ConnectionResetError):
            pass  # the page reloaded or closed while waiting

    def send_file(self, f: Path, ctype: str):
        """A file, or the byte range the browser asked for: a video element seeks and loops with ranges."""
        size = f.stat().st_size
        a, b, code = 0, size - 1, 200
        rng = self.headers.get("range", "")
        if rng.startswith("bytes="):
            try:
                x, y = rng[6:].split(",")[0].split("-")
                a, b = (int(x), min(int(y), size - 1) if y else size - 1) if x else (max(0, size - int(y)), size - 1)
                code = 206
            except ValueError:
                pass
            if code == 206 and not 0 <= a <= b:
                self.send_response(416)
                self.send_header("content-range", f"bytes */{size}")
                self.send_header("content-length", "0")
                return self.end_headers()
        self.send_response(code)
        self.send_header("content-type", ctype)
        self.send_header("accept-ranges", "bytes")
        self.send_header("cache-control", "max-age=3600")
        self.send_header("content-length", str(b - a + 1))
        if code == 206:
            self.send_header("content-range", f"bytes {a}-{b}/{size}")
        self.end_headers()
        try:
            with f.open("rb") as fh:
                fh.seek(a)
                left = b - a + 1
                while left > 0:
                    chunk = fh.read(min(65536, left))
                    if not chunk:
                        break
                    self.wfile.write(chunk)
                    left -= len(chunk)
        except (BrokenPipeError, ConnectionResetError):
            pass

    def do_GET(self):
        u = urllib.parse.urlsplit(self.path)
        p, q = u.path, dict(urllib.parse.parse_qsl(u.query))
        if p in ("/", "/index.html"):
            html = (SRC / "dashboard.html").read_text(encoding="utf-8")
            cfg = json.dumps(load_config(), ensure_ascii=False).replace("<", "\\u003c")
            html = html.replace('"__RUNTIME_CONFIG__";', "window.FD_CONFIG=" + cfg + ";")
            # touchscreen kiosk: no mouse pointer over the dashboard (it is back as soon as another window is in front)
            html = html.replace("</head>", "<style>*{cursor:none !important}</style></head>", 1)
            return self.send(html, "text/html; charset=utf-8")
        if p == "/api/data":
            force = q.get("force") == "1"
            text, err = cached("data", DATA_TTL, lambda: fetch_data(force), force)
            if text is None:
                return self.send(json.dumps({"error": err}), "application/json", 502)
            return self.send(with_local_calendars(text), "application/json")
        if p == "/api/weather":
            try:
                lat, lon = float(q.get("lat", "")), float(q.get("lon", ""))
            except ValueError:
                return self.send(json.dumps({"error": "lat and lon are required"}), "application/json", 400)
            unit = "F" if q.get("unit", "C").upper() == "F" else "C"
            text, err = cached(f"weather-{lat:.2f},{lon:.2f}{unit}", WEATHER_TTL, lambda: fetch_weather(lat, lon, unit))
            if text is None:
                return self.send(json.dumps({"error": err}), "application/json", 502)
            return self.send(text, "application/json")
        if p == "/api/doorbell":
            return self.send(json.dumps({"ring": _bell.ring, "error": _bell.error}), "application/json")
        if p.startswith("/audio/") and p.endswith(".mp3"):
            f = AUDIO / Path(p).name
            if f.is_file():
                return self.send_file(f, "audio/mpeg")
        if p.startswith("/media/") and p.endswith(".mp4"):
            f = MEDIA / Path(p).name
            if f.is_file():
                return self.send_file(f, "video/mp4")
        self.send("not found", "text/plain", 404)

    def do_POST(self):
        # Only the dashboard page itself may post: the custom header keeps other web pages out.
        if self.headers.get("x-nexus") != "1":
            return self.send("not found", "text/plain", 404)
        try:
            body = json.loads(self.rfile.read(int(self.headers.get("content-length") or 0)) or b"{}")
        except ValueError:
            body = {}
        if self.path == "/api/exit":  # the logo was held: stop editions/pi/kiosk.sh and its browser, leaving the desktop
            self.send("{}", "application/json")
            subprocess.run(["pkill", "-f", "editions/pi/kiosk.sh"])
            subprocess.run(["pkill", "-x", "chromium"])
            return
        if self.path == "/api/doorbell/test":  # pretend the bell was pressed, to check the screen
            _bell.ring = {"id": f"test-{time.time():.0f}", "at": int(time.time() * 1000), "kind": "test"}
            return self.send("{}", "application/json")
        if self.path in ("/api/doorbell/stream", "/api/doorbell/stop"):
            try:
                if self.path.endswith("/stream"):
                    return self.send(json.dumps(nest.stream(str(body.get("offerSdp", "")))), "application/json")
                nest.stop(str(body.get("mediaSessionId", "")))
                return self.send("{}", "application/json")
            except Exception as e:
                print("doorbell:", e, flush=True)
                return self.send(json.dumps({"error": str(e)[:200]}), "application/json", 502)
        self.send("not found", "text/plain", 404)

    def log_message(self, *a):
        pass


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8787
    print(f"Nexus on http://127.0.0.1:{port}", flush=True)
    if nest.settings():
        _bell.start()
    ThreadingHTTPServer(("127.0.0.1", port), H).serve_forever()
