#!/usr/bin/env python3
"""Company-level visitor summary for the morning brief (counts only).

Reads the site-visitor-log Worker's /report endpoint. The report token
comes from {{CONFIG_DIR}}/analytics.env (VISITOR_LOG_URL, VISITOR_LOG_TOKEN).
Prints nothing about individuals, because the Worker stores nothing about individuals.

If the Worker is not configured, not deployed, or unreachable, it says so and exits 0:
a missing optional signal must never look like "zero visitors", and must never break
the brief.

Env (from the same file): VISITOR_REPORT_URL (the Worker's /report endpoint) and
VISITOR_LOG_TOKEN. (VISITOR_LOG_WORKER holds the base; VISITOR_LOG_URL is the beacon
path used by the site build, not this script.)
"""
import json
import os
import socket
import sys
import urllib.error
import urllib.request
from pathlib import Path

ENV_FILE = Path.home() / ".config/{{SITE_SLUG}}/analytics.env"


def load_env():
    env = {}
    if ENV_FILE.exists():
        for line in ENV_FILE.read_text().splitlines():
            if "=" in line and not line.lstrip().startswith("#"):
                k, v = line.strip().split("=", 1)
                env[k] = v.strip("'\"")
    return env


def allowed_host(url):
    """Pinned-host rule: only the Worker's own host, over HTTPS, never a private address."""
    from urllib.parse import urlparse
    import ipaddress
    p = urlparse(url)
    if p.scheme != "https" or not p.hostname or not p.hostname.endswith(".workers.dev"):
        return None
    for info in socket.getaddrinfo(p.hostname, 443, proto=socket.IPPROTO_TCP):
        ip = ipaddress.ip_address(info[4][0])
        if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved:
            return None
    return p.hostname


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a):
        return None


def fetch_report(url, token):
    if not allowed_host(url):
        raise ValueError("report URL is not an allowed https workers.dev host")
    final = url.rstrip("/") + "?token=" + token
    # Cloudflare's edge rejects Python's default user-agent with a 403 (error 1010)
    # before the request ever reaches the Worker. Send a plain identified agent.
    req = urllib.request.Request(final, headers={"accept": "application/json", "user-agent": "{{SITE_SLUG}}-brief/1.0"})
    with urllib.request.build_opener(NoRedirect).open(req, timeout=20) as r:
        return json.loads(r.read().decode())


class Refused(Exception):
    """The Worker itself answered 403: the token is wrong."""


class BlockedByEdge(Exception):
    """Cloudflare's edge answered 403 before the Worker ran. Not a token problem."""


def report(url, token):
    """Fetch and classify every failure, so the brief can say which one happened."""
    try:
        return fetch_report(url, token)
    except urllib.error.HTTPError as e:
        body = ""
        try:
            body = e.read().decode()[:300]
        except Exception:
            pass
        if e.code == 403 and "error-1010" in body:
            raise BlockedByEdge("Cloudflare edge blocked this client (error 1010)") from None
        if e.code == 403:
            raise Refused("Worker refused the token") from None
        raise


def main():
    print("## Companies reading the site (visitor log)")
    env = {**os.environ, **load_env()}
    url, token = env.get("VISITOR_REPORT_URL"), env.get("VISITOR_LOG_TOKEN")
    if not url or not token:
        print("Not configured: the visitor-log Worker has not been deployed (no VISITOR_LOG_URL / VISITOR_LOG_TOKEN).")
        return 0
    try:
        r = report(url, token)
    except Refused:
        print("Visitor log refused the token; treat company data as unknown, not zero.")
        return 0
    except BlockedByEdge as e:
        print(f"Visitor log blocked by Cloudflare ({e}); treat company data as unknown, not zero.")
        return 0
    except (ValueError, urllib.error.URLError, socket.timeout, OSError) as e:
        print(f"Visitor log unavailable ({type(e).__name__}); treat company data as unknown, not zero.")
        return 0
    except json.JSONDecodeError:
        print("Visitor log returned something that is not JSON; treat company data as unknown.")
        return 0
    if not r.get("ok"):
        print("Visitor log refused the request (check the report token); treat company data as unknown.")
        return 0

    # A response that says ok but omits its counts must not be shown as "0 visitors":
    # zero is a measurement, and this is not one.
    t = r.get("totals")
    if not isinstance(t, dict) or not isinstance(t.get("pageviews"), int) or not isinstance(t.get("visitors"), int):
        print("Visitor log returned an incomplete report; treat company data as unknown, not zero.")
        return 0
    human, visitors, bots = t["pageviews"], t["visitors"], r.get("botPageviews") or 0
    failed = r.get("failedLookups") or 0
    print(f"{human} human page views from {visitors} visitors in the last {r.get('retentionDays') or 183} days; {bots} crawler page views excluded.")
    kinds = ", ".join(f"{k['kind']} {k['pageviews']}" for k in r.get("byNetworkKind") or [])
    print(f"By network type: {kinds or 'none recorded yet'}")
    orgs = [o for o in r.get("organisations", []) if o.get("organisation")]
    if orgs:
        print("Organisations (not consumer ISPs or hosting):")
        for o in orgs[:12]:
            print(f"  - {o['organisation']}: {o['pageviews']} page view(s) from {o['visitors']} visitor(s)")
    else:
        print("No organisations identified yet.")
    if failed:
        print(f"{failed} lookup(s) failed; those rows carry local data only.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
