#!/usr/bin/env bash
# Installs this config into ~/.claude. Safe to run repeatedly.
set -euo pipefail
SRC="$(cd "$(dirname "$0")" && pwd)"
DEST="$HOME/.claude"
mkdir -p "$DEST/skills"
cp "$SRC/CLAUDE.md" "$DEST/CLAUDE.md"
cp -R "$SRC/skills/." "$DEST/skills/"
if [ -f "$DEST/settings.json" ] && command -v python3 >/dev/null; then
  python3 -I - "$SRC/settings.json" "$DEST/settings.json" <<'PY'
import json,sys
src,dst=sys.argv[1:]
d=json.load(open(dst)); d.update(json.load(open(src)))
json.dump(d,open(dst,'w'),indent=2)
PY
else
  cp "$SRC/settings.json" "$DEST/settings.json"
fi
echo "claude-config installed into $DEST"
