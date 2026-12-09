"""One-time Google sign-in for the Nest doorbell. Run it yourself, in a terminal on the Pi:

    python3 ~/nexus/editions/pi/nest_auth.py

It asks for the OAuth client secret, gives you a link to open while signed in as the doorbell's owner,
and takes the address Google sends you to afterwards. What it stores (nest-secrets.json, readable only
by you) is what lets the dashboard see the doorbell; nothing you type is shown or printed.
"""
import getpass
import json
import os
import sys
import urllib.parse
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import nest  # noqa: E402

REDIRECT = "https://www.google.com"


def main():
    c = nest.load(nest.CONF)
    for k in ("device_project_id", "client_id", "subscription"):
        if not c.get(k):
            sys.exit(f"{nest.CONF} is missing \"{k}\"")
    secret = getpass.getpass("OAuth client secret (hidden): ").strip()
    link = (f"https://nestservices.google.com/partnerconnections/{c['device_project_id']}/auth?"
            + urllib.parse.urlencode({"redirect_uri": REDIRECT, "access_type": "offline", "prompt": "consent",
                                      "client_id": c["client_id"], "response_type": "code", "scope": nest.SCOPES}))
    print("\n1. Open this link in a browser where only the doorbell's Google account is signed in:\n")
    print(link)
    print("\n2. Allow access to the doorbell (turn on every switch for it), then continue to the end.")
    print("3. You land on google.com. Copy the whole address from the address bar.\n")
    pasted = getpass.getpass("Paste that address here (hidden): ").strip()
    code = urllib.parse.parse_qs(urllib.parse.urlsplit(pasted).query).get("code", [pasted])[0]
    try:
        r = nest.call(nest.TOKEN_URL, {"client_id": c["client_id"], "client_secret": secret, "code": code,
                                       "grant_type": "authorization_code", "redirect_uri": REDIRECT}, form=True)
    except RuntimeError as e:
        sys.exit(f"Google refused the sign-in: {e}\nCodes work once and only for a few minutes: run this again.")
    if not r.get("refresh_token"):
        sys.exit("Google gave no long-lived sign-in. Run this again; the link asks for consent each time.")
    fd = os.open(nest.SECRETS, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        json.dump({"client_secret": secret, "refresh_token": r["refresh_token"]}, f)
    print(f"\nSigned in. Saved to {nest.SECRETS}")
    try:
        print("Doorbell found:", nest.doorbell()["label"])
    except RuntimeError as e:
        print("But the doorbell is not visible:", e)
    try:
        nest.call(f"{nest.PUBSUB}/{c['subscription']}:pull", {"maxMessages": 1, "returnImmediately": True}, nest.access_token())
        print("Ring events: the subscription can be read.")
    except RuntimeError as e:
        print("But ring events can't be read:", e)
        print("If the Cloud project belongs to another account, give this account the Pub/Sub Subscriber role on the subscription.")
    print("\nThe dashboard picks this up by itself within a minute.")


if __name__ == "__main__":
    main()
