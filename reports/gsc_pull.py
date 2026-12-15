#!/usr/bin/env python3
"""Permanent GSC metrics pull — the department's own Google access.

Uses the OAuth token saved at {{CONFIG_DIR}}/gsc/token.json (refreshes transparently
via the client secret). Never depends on the wedged MCP helper. Free, read-only.
SSRF-hardened: https-only, pinned hosts as module constants, resolved-IP public
checks before every request, no redirects. Property: sc-domain:{{SITE_HOST}}.

Pulls: 28d + 7d totals, top pages (25), top queries (25). Writes a dated JSON
into seo/results/ and prints a compact digest.
"""
import ipaddress
import json
import socket
import time
import urllib.request
from datetime import date, timedelta
from pathlib import Path

TOKEN_FILE = Path("{{CONFIG_DIR}}/gsc/token.json")
CS_FILE = Path("{{CONFIG_DIR}}/gsc/client_secret.json")
SITE = "sc-domain:{{SITE_HOST}}"
OAUTH_HOST = "oauth2.googleapis.com"
OAUTH_PATH = "/token"
API_HOST = "searchconsole.googleapis.com"
API_PATH = "/webmasters/v3/sites/sc-domain%3A{{SITE_HOST}}/searchAnalytics/query"
OUT = Path(__file__).resolve().parent / "results"


def assert_public(host):
    infos = socket.getaddrinfo(host, 443, proto=socket.IPPROTO_TCP)
    if not infos:
        raise RuntimeError(f"no DNS resolution for {host}")
    for info in infos:
        ip = ipaddress.ip_address(info[4][0])
        if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved:
            raise RuntimeError(f"{host} resolved to non-public address {ip}")


def no_redirect_opener():
    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, *a):
            return None
    return urllib.request.build_opener(NoRedirect)


def refresh_access_token():
    tok = json.loads(TOKEN_FILE.read_text())
    cs = json.loads(CS_FILE.read_text())["installed"]
    if tok.get("expiry_epoch") and time.time() < tok["expiry_epoch"] - 60:
        return tok["access_token"]
    assert_public(OAUTH_HOST)
    fields = {
        "client_id": cs["client_id"],
        "client_secret": cs["client_secret"],
        "refresh_token": tok["refresh_token"],
        "grant_type": "refresh_token",
    }
    data = "&".join(f"{k}={v}" for k, v in fields.items()).encode()
    req = urllib.request.Request(f"https://{OAUTH_HOST}{OAUTH_PATH}", data=data,
                                 headers={"Content-Type": "application/x-www-form-urlencoded"})
    with no_redirect_opener().open(req, timeout=30) as r:
        new = json.loads(r.read().decode())
    tok["access_token"] = new["access_token"]
    tok["expiry_epoch"] = time.time() + new.get("expires_in", 3600) - 60
    TOKEN_FILE.write_text(json.dumps(tok, indent=1))
    return tok["access_token"]


def pull(token, days, dims):
    end = date.today() - timedelta(days=1)
    start = end - timedelta(days=days - 1)
    payload = {"startDate": start.isoformat(), "endDate": end.isoformat(), "rowLimit": 25}
    if dims:
        payload["dimensions"] = dims
    assert_public(API_HOST)
    req = urllib.request.Request(f"https://{API_HOST}{API_PATH}", data=json.dumps(payload).encode(), headers={
        "Content-Type": "application/json", "Authorization": f"Bearer {token}"})
    with no_redirect_opener().open(req, timeout=60) as r:
        return json.loads(r.read().decode())


def main():
    token = refresh_access_token()
    stamp = date.today().isoformat()
    out = {
        "pulled": stamp,
        "totals_28d": pull(token, 28, []),
        "totals_7d": pull(token, 7, []),
        "pages_28d": pull(token, 28, ["page"]).get("rows", []),
        "queries_28d": pull(token, 28, ["query"]).get("rows", []),
        "query_page_28d": pull(token, 28, ["query", "page"]).get("rows", []),
    }
    OUT.mkdir(exist_ok=True)
    (OUT / f"gsc-manual-{stamp}.json").write_text(json.dumps(out, indent=1))
    t28 = (out["totals_28d"].get("rows") or [{}])[0]
    print(f"28d: {t28.get('clicks', 0)} clicks / {t28.get('impressions', 0)} impressions / pos {round(t28.get('position', 0), 1)}")
    t7 = (out["totals_7d"].get("rows") or [{}])[0]
    print(f"7d:  {t7.get('clicks', 0)} clicks / {t7.get('impressions', 0)} impressions")
    print(f"pages: {len(out['pages_28d'])} | queries: {len(out['queries_28d'])}")
    print(f"wrote {OUT / ('gsc-manual-' + stamp + '.json')}")


if __name__ == "__main__":
    main()
