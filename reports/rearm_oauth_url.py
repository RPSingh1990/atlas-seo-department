#!/usr/bin/env python3
"""Re-arm the GSC OAuth capture listener (loopback :8899, 2-hour window).

Run in the BACKGROUND by the morning wake whenever {{CONFIG_DIR}}/gsc/token.json is
missing, so the owner's next click completes the OAuth exchange without any
further coordination. Prints the auth URL to stdout as well, so the wake brief
can carry it as a clickable link.

Exit 0 when armed. This script never handles secrets in output.
"""
import json
import sys
import urllib.parse
from pathlib import Path

CS = Path("{{CONFIG_DIR}}/gsc/client_secret.json")
PORT = 8899

if not CS.exists():
    print("client_secret.json missing")
    sys.exit(1)

cs = json.loads(CS.read_text())["installed"]
params = {
    "client_id": cs["client_id"],
    "redirect_uri": f"http://localhost:{PORT}",
    "response_type": "code",
    "scope": "https://www.googleapis.com/auth/webmasters.readonly",
    "access_type": "offline",
    "prompt": "consent",
    "include_granted_scopes": "true",
}
url = "https://accounts.google.com/o/oauth2/v2/auth?" + urllib.parse.urlencode(params)
print("AUTH URL:", url)
print("Run the listener variant in the wake session (capture + exchange + save token.json).")
