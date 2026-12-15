#!/bin/bash
# ATLAS COST GUARD (owner order 2026-10-15: Atlas/SEO = free LiteLLM groups only,
# no paid leg, internal crons stay paused). Daily 09:15 via LaunchAgent
# com.example.atlas-cost-guard. Silent when clean; macOS notification + log on violation.
LOG="$HOME/Library/Logs/atlas-cost-guard.log"
ts() { date "+%Y-%m-%d %H:%M:%S"; }
problems=()

# 1) Fence wrapper intact on all three entry points (a uv tool upgrade overwrites them).
for entry in hermes hermes-agent hermes-acp; do
  grep -q "ATLAS-COST-FENCE v1" "$HOME/.local/bin/$entry" 2>/dev/null \
    || problems+=("fence wrapper missing from ~/.local/bin/$entry")
  [ -e "$HOME/.local/bin/$entry.real" ] || problems+=("~/.local/bin/$entry.real missing")
done

# 2) Hermes config still free-only (same scan the fence runs).
python3 - <<'PY' || problems+=("hermes config no longer free-only")
import re, sys
try:
    raw = open("{{HOME}}/.hermes/config.yaml").read().splitlines()
except OSError:
    sys.exit(1)
code = "\n".join(l for l in raw if not l.lstrip().startswith("#"))
paid_sub = re.search(r"deepseek|kimi|moonshot|glm-4|mimo-v", code, re.I)
paid_group = re.search(r"^\s*(?:default|model)\s*:\s*(?:deep\b|judge\b|dex/|alfred/)", code, re.M)
fb = re.search(r"^fallback_model:", code, re.M)
paid_fb = False
if fb:
    block = re.split(r"^\S", code[fb.end():], maxsplit=1)[0]
    paid_fb = bool(re.search(r"deepseek|kimi|moonshot|glm-4|mimo-v", block, re.I)
                   or re.search(r"^\s*(?:default|model)\s*:\s*(?:deep\b|judge\b|dex/|alfred/)", block, re.M))
sys.exit(1 if (paid_sub or paid_group or paid_fb) else 0)
PY

# 3) The three SEO department crons are still paused.
python3 - <<'PY' || problems+=("SEO crons no longer paused (seo-morning/seo-evening/seo-scout)")
import json, sys
jobs = json.load(open("{{HOME}}/.hermes/cron/jobs.json"))
jobs = jobs if isinstance(jobs, list) else jobs.get("jobs", [])
watch = {"seo-morning", "seo-evening", "seo-scout"}
bad = [j.get("name") for j in jobs if j.get("name") in watch and j.get("state") != "paused"]
if bad:
    print("not paused: " + ", ".join(str(b) for b in bad))
    sys.exit(1)
PY

# 4) Department heartbeat fresh (wake ran, verdict scan ran, gates ran, GSC age tracked).
hb_out="$(python3 {{SITE_DIR}}/seo/heartbeat_check.py 2>&1)"
hb_code=$?
case $hb_code in
  0) ;;
  1) problems+=("advisory: ${hb_out#Atlas heartbeat advisory: }") ;;
  *) problems+=("heartbeat critical: $hb_out") ;;
esac

if [ ${#problems[@]} -gt 0 ]; then
  msg="$(printf '%s; ' "${problems[@]}")"
  echo "$(ts) VIOLATION: $msg" >> "$LOG"
  osascript -e "display notification \"${problems[*]}\" with title \"Atlas cost guard\" sound name \"Basso\"" >/dev/null 2>&1
else
  echo "$(ts) clean" >> "$LOG"
fi
