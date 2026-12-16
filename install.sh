#!/usr/bin/env bash
# Installs this config into ~/.claude. Safe to run repeatedly.
set -euo pipefail
SRC="$(cd "$(dirname "$0")" && pwd)"
DEST="$HOME/.claude"
mkdir -p "$DEST/skills"
cp "$SRC/CLAUDE.md" "$DEST/CLAUDE.md"
# Remove skills an earlier run installed that the repo no longer has. The
# manifest lists only skills from this repo, so other skills are left alone.
MANIFEST="$DEST/skills/.claude-config-manifest"
if [ -f "$MANIFEST" ]; then
  while IFS= read -r name; do
    case "$name" in ''|*/*|.*) continue ;; esac
    [ -d "$SRC/skills/$name" ] || rm -rf "${DEST:?}/skills/$name"
  done <"$MANIFEST"
fi
cp -R "$SRC/skills/." "$DEST/skills/"
(cd "$SRC/skills" && for d in */; do echo "${d%/}"; done) >"$MANIFEST"
if [ -f "$DEST/settings.json" ] && command -v python3 >/dev/null; then
  python3 -I - "$SRC/settings.json" "$DEST/settings.json" <<'PY'
import json,sys
src,dst=sys.argv[1:]
d=json.load(open(dst))
# Merge one level deep so keys like enabledPlugins keep what the setup script added.
for k,v in json.load(open(src)).items():
  d[k]={**d[k],**v} if isinstance(v,dict) and isinstance(d.get(k),dict) else v
json.dump(d,open(dst,'w'),indent=2)
PY
else
  cp "$SRC/settings.json" "$DEST/settings.json"
fi
echo "claude-config installed into $DEST"
