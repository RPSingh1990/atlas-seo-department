#!/usr/bin/env python3
"""OAuth capture listener — armed by the wake when a re-arm is pending.

Serves http://localhost:8899, waits for Google to redirect back with ?code=,
exchanges it via the installed client secret, saves {{CONFIG_DIR}}/gsc/token.json
(0600), and prints confirmation. Runs until captured or killed.

Run: python3 seo/oauth_capture.py
"""
import ipaddress
import json
import socket
import time
import urllib.parse
import urllib.request
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

CS_FILE = Path("{{CONFIG_DIR}}/gsc/client_secret.json")
TOKEN_FILE = Path("{{CONFIG_DIR}}/gsc/token.json")
OAUTH_HOST = "oauth2.googleapis.com"
OAUTH_PATH = "/token"
REDIRECT = "http://localhost:8899"


def assert_public(host):
    infos = socket.getaddrinfo(host, 443, proto=socket.IPPROTO_TCP)
    for info in infos:
        ip = ipaddress.ip_address(info[4][0])
        if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved:
            raise RuntimeError(f"{host} resolved to non-public address {ip}")


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        qs = urllib.parse.urlparse(self.path).query
        params = urllib.parse.parse_qs(qs)
        code = (params.get("code") or [""])[0]
        if not code:
            self.send_response(200)
            self.send_header("Content-Type", "text/html")
            self.end_headers()
            self.wfile.write(b"<h1>Waiting for the Google redirect...</h1>")
            return
        cs = json.loads(CS_FILE.read_text())["installed"]
        assert_public(OAUTH_HOST)
        fields = {
            "code": code,
            "client_id": cs["client_id"],
            "client_secret": cs["client_secret"],
            "redirect_uri": REDIRECT,
            "grant_type": "authorization_code",
        }
        data = "&".join(f"{k}={urllib.parse.quote(v, safe='')}" for k, v in fields.items()).encode()
        req = urllib.request.Request(
            f"https://{OAUTH_HOST}{OAUTH_PATH}", data=data,
            headers={"Content-Type": "application/x-www-form-urlencoded"})
        with urllib.request.build_opener().open(req, timeout=30) as r:
            new = json.loads(r.read().decode())
        if "refresh_token" not in new:
            msg = "<h1>No refresh_token returned — re-run the auth URL (prompt=consent required).</h1>"
            self.send_response(200)
            self.send_header("Content-Type", "text/html")
            self.end_headers()
            self.wfile.write(msg.encode())
            Handler.captured = "error"
            return
        TOKEN_FILE.parent.mkdir(parents=True, exist_ok=True)
        TOKEN_FILE.write_text(json.dumps({
            "access_token": new["access_token"],
            "refresh_token": new["refresh_token"],
            "expiry_epoch": time.time() + new.get("expires_in", 3600) - 60,
        }, indent=1))
        TOKEN_FILE.chmod(0o600)
        self.send_response(200)
        self.send_header("Content-Type", "text/html")
        self.end_headers()
        self.wfile.write(b"<h1>Captured. The pull works again. You can close this tab.</h1>")
        Handler.captured = "ok"


Handler.captured = None


def main():
    server = HTTPServer(("localhost", 8899), Handler)
    server.timeout = 30  # so handle_request() returns periodically and the deadline is honored
    print(f"listening on {REDIRECT} — waiting for the Google redirect...", flush=True)
    deadline = time.time() + 43200  # 12h: survives across wakes; re-armed daily by the 09:00 wake
    while time.time() < deadline and Handler.captured is None:
        server.handle_request()
    print("captured: " + str(Handler.captured) if Handler.captured else "window expired (12h) — re-arm on the next wake", flush=True)


if __name__ == "__main__":
    main()
