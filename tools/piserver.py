"""Raspberry Pi server: serves the dashboard locally, with calendar data from the Apps Script JSON feed.

Usage:  python3 tools/piserver.py [port]        then open http://127.0.0.1:8787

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

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "src"
AUDIO = ROOT / "audio"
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
    marks = AUDIO / "marks.json"
    if marks.exists():
        cfg["mantraMarks"] = json.loads(marks.read_text(encoding="utf-8"))
    for mid in cfg.get("mantraAudio", {}):  # the recordings are on the Pi: no Drive round trip
        if (AUDIO / f"{mid}.mp3").exists():
            cfg["mantraAudio"][mid] = f"audio/{mid}.mp3"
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
            return self.send(text, "application/json")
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
                return self.send(f.read_bytes(), "audio/mpeg")
        self.send("not found", "text/plain", 404)

    def do_POST(self):
        # Only the dashboard page itself may post: the custom header keeps other web pages out.
        if self.headers.get("x-nexus") != "1":
            return self.send("not found", "text/plain", 404)
        try:
            body = json.loads(self.rfile.read(int(self.headers.get("content-length") or 0)) or b"{}")
        except ValueError:
            body = {}
        if self.path == "/api/exit":  # the logo was held: stop pi/kiosk.sh and its browser, leaving the desktop
            self.send("{}", "application/json")
            subprocess.run(["pkill", "-f", "nexus/pi/kiosk.sh"])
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
