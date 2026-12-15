#!/usr/bin/env python3
"""Ping IndexNow for pages on {{SITE_HOST}}.

Usage: python3 scripts/indexnow.py {{SITE_URL}}/writing/<slug> [more urls ...]

The key lives in seo/indexnow-key.txt (never in this file) and is served publicly at
{{SITE_URL}}/<key>.txt, as IndexNow requires. Only {{SITE_HOST}} URLs
are accepted. The endpoint is a fixed constant, resolved and refused if it falls inside
private, loopback, link-local, reserved or multicast space; redirects are not followed.
"""
import ipaddress
import json
import pathlib
import re
import socket
import sys
import urllib.error
import urllib.request

HOST = "{{SITE_HOST}}"
ENDPOINT = "https://api.indexnow.org/indexnow"
KEY_FILE = pathlib.Path(__file__).resolve().parent.parent / "seo" / "indexnow-key.txt"


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def endpoint_is_safe():
    """The fixed endpoint must resolve to public addresses only."""
    try:
        infos = socket.getaddrinfo("api.indexnow.org", 443, proto=socket.IPPROTO_TCP)
    except OSError:
        return False
    for info in infos:
        ip = ipaddress.ip_address(info[4][0])
        if (ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved
                or ip.is_multicast or ip.is_unspecified):
            return False
    return True


def main():
    urls = [url for url in sys.argv[1:] if re.match(rf"^https://{HOST}/[^\s]*$", url)]
    if not urls:
        sys.exit("give at least one {{SITE_URL}}/ URL")
    key = KEY_FILE.read_text(encoding="utf-8").strip()
    if not re.fullmatch(r"[a-f0-9]{8,128}", key):
        sys.exit("indexnow key file missing or malformed")
    if not endpoint_is_safe():
        sys.exit("indexnow endpoint did not resolve to a public address")
    payload = {"host": HOST, "key": key,
               "keyLocation": f"https://{HOST}/{key}.txt", "urlList": urls}
    request = urllib.request.Request(
        ENDPOINT, data=json.dumps(payload).encode("utf-8"), method="POST",
        headers={"Content-Type": "application/json; charset=utf-8"})
    opener = urllib.request.build_opener(NoRedirect)
    try:
        with opener.open(request, timeout=20) as response:
            body = response.read().decode("utf-8", "replace").strip()
            print(f"indexnow: {response.status} ({'accepted' if response.status in (200, 202) else 'check'}) "
                  f"{len(urls)} url(s){': ' + body[:120] if body else ''}")
    except urllib.error.HTTPError as error:
        print(f"indexnow: HTTP {error.code} {error.read().decode('utf-8', 'replace')[:160]}")
        sys.exit(1)
    except (urllib.error.URLError, TimeoutError, OSError) as error:
        print(f"indexnow: no answer ({type(error).__name__})")
        sys.exit(1)


if __name__ == "__main__":
    main()
