#!/usr/bin/env bash
# Atlas bootstrap: fill the template with this machine's paths and public values,
# then put each part where the playbook and the checkers expect it.
# Secrets are never entered here; see ATLAS.md, section "Secrets".
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")"
exec python3 tools/bootstrap.py "$@"
