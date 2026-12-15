#!/usr/bin/env bash
# Install the borrowed tools and skills Atlas calls by name.
#
# Each one is pinned to the commit the reference machine runs, so a new machine
# gets the behaviour the playbook was written against. Everything is free and
# open source; licences are listed in ATLAS.md, section "Sources".
#
# Values come from the same config/atlas.env that bootstrap.sh uses.
#   bash install-tools.sh              first install
#   bash install-tools.sh --force      re-clone and replace the pinned copies
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")"

ENV_FILE="config/atlas.env"
[ -f "$ENV_FILE" ] || cp config/atlas.example.env "$ENV_FILE"

get() { python3 tools/render.py show "$ENV_FILE" | grep -E "^$1=" | head -1 | cut -d= -f2-; }
TOOLS_DIR="$(get TOOLS_DIR)"
SKILLS_DIR="$(get SKILLS_DIR)"
TOOLS_DIR="${TOOLS_DIR:-$HOME/tools}"
SKILLS_DIR="${SKILLS_DIR:-$HOME/.zcode/skills}"
FORCE=0
if [ "${1:-}" = "--force" ]; then FORCE=1; fi

command -v git >/dev/null || { echo "git is required"; exit 1; }

safe_rm() {  # only ever remove inside the three install roots, never a bare or home path
  case "$1" in
    "$TOOLS_DIR"/*|"$SKILLS_DIR"/*|"$TMP"/*) rm -rf -- "$1" ;;
    *) echo "refusing to remove '$1'"; exit 1 ;;
  esac
}

fetch() {  # fetch <owner/repo> <commit> <destination>
  local repo="$1" commit="$2" dest="$3"
  if [ -d "$dest/.git" ]; then
    [ "$FORCE" = 1 ] || { echo "kept   $dest (use --force to replace)"; return; }
    safe_rm "$dest"
  fi
  mkdir -p "$(dirname "$dest")"
  git clone --quiet "https://github.com/$repo.git" "$dest"
  git -C "$dest" checkout --quiet "$commit"
  echo "cloned $repo @ $commit -> $dest"
}

skill() {  # skill <clone-dir> <path-inside-clone> <skill-name>
  local src="$1/$2" name="$3" dest="$SKILLS_DIR/$3"
  [ -d "$src" ] || { echo "missing $src in clone; upstream layout changed"; exit 1; }
  if [ -d "$dest" ]; then
    [ "$FORCE" = 1 ] || { echo "kept   $dest"; return; }
    safe_rm "$dest"
  fi
  mkdir -p "$SKILLS_DIR"
  cp -R "$src" "$dest"
  echo "skill  $name -> $dest"
}

mkdir -p "$TOOLS_DIR"

# Hook scoring (tools/hook-check/hook_check.py loads these two by path)
fetch Sohamp2809/viral-ink 1869850 "$TOOLS_DIR/viral-ink"
fetch Jakeschincariol/linkedin-agent-skill add2c23 "$TOOLS_DIR/linkedin-agent-skill"
# AI-visibility readiness score (Sunday cluster review)
fetch jianruntech/geo-score 076c2db "$TOOLS_DIR/geo-score"

# Skills the playbook names
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT
fetch coreyhaines31/marketingskills 2bf95edb4e "$TMP/marketingskills"
for name in copy-editing content-strategy marketing-loops competitor-profiling reverse-engineer-marketing social; do
  skill "$TMP/marketingskills" "skills/$name" "$name"
done
fetch aaron-he-zhu/aaron-marketing-skills 0c914b164c1e82dc508da6b994415b8f482aec3a "$TMP/aaron"
skill "$TMP/aaron" "seo-geo/implement/content-writer" content-writer
skill "$TMP/aaron" "seo-geo/survey/keyword-research" keyword-research
skill "$TMP/aaron" "seo-geo/survey/serp-analysis" serp-analysis
skill "$TMP/aaron" "seo-geo/survey/content-gap-analysis" content-gap-analysis
skill "$TMP/aaron" "seo-geo/implement/geo-content-optimizer" geo-content-optimizer
fetch addyosmani/web-quality-skills afa8da9421 "$TMP/web-quality"
for name in web-quality-audit core-web-vitals performance seo accessibility best-practices; do
  skill "$TMP/web-quality" "skills/$name" "$name"
done
fetch weijt606/anti-vibe-writing c92b36064f "$TMP/anti-vibe"
skill "$TMP/anti-vibe" "skills/anti-vibe-writing" anti-vibe-writing

echo
echo "install-tools: done."
echo "  tools  -> $TOOLS_DIR"
echo "  skills -> $SKILLS_DIR"
echo "Proof: python3 \"$TOOLS_DIR/hook-check/hook_check.py\" fixtures/post-sample.txt --no-log"
