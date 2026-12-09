"""Google Nest doorbell for the Pi dashboard: ring events and the live video stream.

Uses Google's Smart Device Management API. Settings are in nest.json (see editions/pi/nest.example.json),
the sign-in made by editions/pi/nest_auth.py is in nest-secrets.json; both stay on the Pi, out of git.

  - A background thread pulls the Pub/Sub subscription and remembers the latest ring.
  - stream() swaps the browser's WebRTC offer for the doorbell's answer; stop() ends the stream.

The API is listen-only: video and the visitor's audio come in, nothing can be said back through it.
"""
import base64
import json
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CONF = ROOT / "nest.json"
SECRETS = ROOT / "nest-secrets.json"
SDM = "https://smartdevicemanagement.googleapis.com/v1"
PUBSUB = "https://pubsub.googleapis.com/v1"
TOKEN_URL = "https://oauth2.googleapis.com/token"
SCOPES = "https://www.googleapis.com/auth/sdm.service https://www.googleapis.com/auth/pubsub"
CHIME = "sdm.devices.events.DoorbellChime.Chime"
PERSON = "sdm.devices.events.CameraPerson.Person"

_lock = threading.Lock()
_token = {"value": None, "expires": 0}
_device = {}


def load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


def settings() -> dict:
    """What the page needs to know; None when no doorbell is set up."""
    c = load(CONF)
    if not c.get("device_project_id"):
        return None
    return {"seconds": int(c.get("seconds", 60)), "atNight": bool(c.get("at_night", True)),
            "sound": bool(c.get("sound", True)), "signedIn": bool(load(SECRETS).get("refresh_token"))}


def call(url: str, body=None, token=None, form=False, timeout=30) -> dict:
    data, headers = None, {}
    if body is not None:
        data = (urllib.parse.urlencode(body) if form else json.dumps(body)).encode("utf-8")
        headers["content-type"] = "application/x-www-form-urlencoded" if form else "application/json"
    if token:
        headers["authorization"] = "Bearer " + token
    req = urllib.request.Request(url, data=data, headers=headers, method="POST" if data is not None else "GET")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.loads(r.read() or b"{}")
    except urllib.error.HTTPError as e:
        try:
            err = json.loads(e.read()).get("error", {})
            detail = err.get("message") if isinstance(err, dict) else str(err)
        except Exception:
            detail = ""
        raise RuntimeError(f"HTTP {e.code} {detail or e.reason}"[:240]) from None


def access_token() -> str:
    with _lock:
        if _token["value"] and time.time() < _token["expires"] - 60:
            return _token["value"]
        c, s = load(CONF), load(SECRETS)
        if not s.get("refresh_token"):
            raise RuntimeError("not signed in: run editions/pi/nest_auth.py")
        r = call(TOKEN_URL, {"client_id": c["client_id"], "client_secret": s["client_secret"],
                             "refresh_token": s["refresh_token"], "grant_type": "refresh_token"}, form=True)
        _token.update(value=r["access_token"], expires=time.time() + int(r.get("expires_in", 3600)))
        return _token["value"]


def doorbell() -> dict:
    """The first doorbell on the account: {"name": API path, "label": its name in the Google Home app}."""
    if not _device:
        c = load(CONF)
        devices = call(f"{SDM}/enterprises/{c['device_project_id']}/devices", token=access_token()).get("devices", [])
        for d in devices:
            if d.get("type") == "sdm.devices.types.DOORBELL":
                label = (d.get("traits", {}).get("sdm.devices.traits.Info", {}).get("customName")
                         or (d.get("parentRelations") or [{}])[0].get("displayName") or "Doorbell")
                _device.update(name=d["name"], label=label)
                break
        else:
            raise RuntimeError(f"no doorbell among the {len(devices)} devices this sign-in can see")
    return _device


def command(name: str, params: dict) -> dict:
    return call(f"{SDM}/{doorbell()['name']}:executeCommand",
                {"command": "sdm.devices.commands.CameraLiveStream." + name, "params": params},
                token=access_token()).get("results", {})


def stream(offer_sdp: str) -> dict:
    r = command("GenerateWebRtcStream", {"offerSdp": offer_sdp})
    return {"answerSdp": r.get("answerSdp"), "mediaSessionId": r.get("mediaSessionId"), "expiresAt": r.get("expiresAt")}


def stop(session_id: str) -> None:
    command("StopWebRtcStream", {"mediaSessionId": session_id})


class Watcher(threading.Thread):
    """Pulls doorbell events; .ring is the latest one the page should show, .error the last problem."""

    def __init__(self):
        super().__init__(daemon=True)
        self.ring = None
        self.error = None

    def announce(self, kind: str, ident: str) -> None:
        if self.ring and time.time() * 1000 - self.ring["at"] < 20000:
            return  # one press arrives as several messages
        at = int(time.time() * 1000)
        # Google's event ids repeat from one press to the next ("n:1"), so the time makes each ring distinct
        self.ring = {"id": f"{ident}@{at}", "at": at, "kind": kind}
        print(f"doorbell: {kind}", flush=True)

    def run(self):
        while True:
            if not load(SECRETS).get("refresh_token"):
                self.error = "not signed in"
                time.sleep(15)
                continue
            try:
                self.poll()
                self.error = None
            except Exception as e:
                self.error = str(e)[:200]
                print("doorbell:", self.error, flush=True)
                time.sleep(30)

    def poll(self):
        c = load(CONF)
        token = access_token()
        # waits at Google until something happens (or about a minute passes), so a ring arrives at once
        got = call(f"{PUBSUB}/{c['subscription']}:pull", {"maxMessages": 10}, token, timeout=120).get("receivedMessages", [])
        if not got:
            return
        call(f"{PUBSUB}/{c['subscription']}:acknowledge", {"ackIds": [m["ackId"] for m in got]}, token)
        wanted = {CHIME: "ring"}
        if c.get("person"):
            wanted[PERSON] = "person"
        for m in got:
            try:
                data = json.loads(base64.b64decode(m["message"]["data"]))
                when = datetime.fromisoformat(data["timestamp"].replace("Z", "+00:00"))
            except Exception:
                continue
            if (datetime.now(timezone.utc) - when).total_seconds() > 90:
                continue  # stale: the Pi was off or offline when it happened
            events = data.get("resourceUpdate", {}).get("events", {})
            for name, kind in wanted.items():
                if name in events:
                    self.announce(kind, events[name].get("eventId") or m["message"].get("messageId", ""))
