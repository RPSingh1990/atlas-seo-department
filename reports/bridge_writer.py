#!/usr/bin/env python3
"""Write Atlas's half of the Alfred bridge: what {{OWNER_NAME}} published today.

Contract: {{BRIDGE_DIR}}/CONTRACT.md (schema atlas-to-alfred/content@1).
Atlas writes ONLY atlas-to-alfred/. Atomic write (temp file + rename). Idempotent per
(type, title): re-running the same day does not duplicate an item.

Usage:
  bridge_writer.py --type essay --title "Agent registry: ..." \
      --url {{SITE_URL}}/writing/agent-registry-what-it-is \
      --family agent-registry --question "Do we build an agent registry or buy one?" \
      --li drafted
  bridge_writer.py --type linkedin_post --title "Agent registry post" \
      --family agent-registry --question "..." --li delivered_to_owner
"""
import argparse
import json
import os
import sys
import tempfile
from datetime import date, datetime, timezone
from pathlib import Path

OUT_DIR = Path.home() / "ZCodeProject/agent-bridge/atlas-to-alfred"
SCHEMA = "atlas-to-alfred/content@1"
TYPES = {"essay", "linkedin_post"}
LI_STATES = {"drafted", "delivered_to_owner", "owner_posted_unknown"}


def write_atomic(path: Path, text: str) -> None:
    fd, tmp = tempfile.mkstemp(dir=str(path.parent), prefix=".tmp-", suffix=".json")
    try:
        with os.fdopen(fd, "w") as f:
            f.write(text)
        os.replace(tmp, path)
    except BaseException:
        if os.path.exists(tmp):
            os.unlink(tmp)
        raise


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--type", required=True, choices=sorted(TYPES))
    ap.add_argument("--title", required=True)
    ap.add_argument("--url", default="")
    ap.add_argument("--family", required=True)
    ap.add_argument("--question", required=True)
    ap.add_argument("--li", required=True, choices=sorted(LI_STATES))
    ap.add_argument("--date", default=date.today().isoformat(), help="YYYY-MM-DD (defaults to today)")
    ap.add_argument("--published", default="", help="ISO timestamp when it actually went live (backfills default to 12:00 UTC on --date)")
    a = ap.parse_args()

    try:
        date.fromisoformat(a.date)
    except ValueError:
        print(f"bad --date {a.date!r}; expected YYYY-MM-DD", file=sys.stderr)
        return 2
    if a.published:
        try:
            published_at = datetime.fromisoformat(a.published.replace("Z", "+00:00"))
            if published_at.tzinfo is None:
                published_at = published_at.replace(tzinfo=timezone.utc)
            published_iso = published_at.astimezone(timezone.utc).isoformat()
        except ValueError:
            print(f"bad --published {a.published!r}; expected an ISO timestamp", file=sys.stderr)
            return 2
    else:
        # Backfilled items land at noon on --date, so Alfred's day-level correlation
        # is not thrown off by a write time hours after the thing actually shipped.
        published_iso = datetime.fromisoformat(a.date).replace(hour=12, tzinfo=timezone.utc).isoformat()
    if a.type == "essay" and not a.url.startswith("{{SITE_URL}}/"):
        print("an essay item needs a {{SITE_HOST}} --url", file=sys.stderr)
        return 2

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    target = OUT_DIR / f"content-{a.date}.json"
    doc = {"schema": SCHEMA, "generated_at": "", "items": []}
    if target.exists():
        try:
            existing = json.loads(target.read_text())
            if isinstance(existing, dict) and existing.get("schema") == SCHEMA and isinstance(existing.get("items"), list):
                doc = existing
            else:
                print(f"{target.name} has an unexpected shape; refusing to overwrite it.", file=sys.stderr)
                return 1
        except json.JSONDecodeError:
            print(f"{target.name} is not valid JSON; refusing to overwrite it.", file=sys.stderr)
            return 1

    key = (a.type, a.title)
    for it in doc["items"]:
        if isinstance(it, dict) and (it.get("type"), it.get("title")) == key:
            print(f"already recorded today: {a.type} / {a.title}")
            return 0

    doc["items"].append({
        "type": a.type,
        "title": a.title,
        "url": a.url if a.type == "essay" else "",
        "published_at": published_iso,
        "topic_family": a.family,
        "buyer_question": a.question,
        "li_post_status": a.li if a.type == "essay" else "delivered_to_owner",
    })
    doc["generated_at"] = datetime.now(timezone.utc).isoformat()
    write_atomic(target, json.dumps(doc, indent=1) + "\n")
    write_atomic(OUT_DIR / "STATUS.json", json.dumps({
        "last_run": doc["generated_at"],
        "last_success": doc["generated_at"],
        "last_error": "",
        "items_today": len(doc["items"]),
    }, indent=1) + "\n")
    print(f"wrote {target.name} ({len(doc['items'])} item(s))")
    return 0


if __name__ == "__main__":
    sys.exit(main())
