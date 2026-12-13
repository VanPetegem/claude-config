# claude-config

Global Claude Code config (CLAUDE.md, user skills, settings) for Claude Code on the web.

Cloud environment setup script (the repo is public, so no token is needed):

```bash
[ -x claude-config/install.sh ] || git clone --depth 1 https://github.com/VanPetegem/claude-config.git /tmp/claude-config
if [ -x claude-config/install.sh ]; then claude-config/install.sh; else /tmp/claude-config/install.sh; fi
```

The first line covers sessions started without this repo attached; when it is attached, the session's own checkout is used.

Cloud sessions allow only `gh api` (REST): `gh pr` and `gh issue` are refused. The `merge` and `issue` skills carry a "Claude Code on the web" section with the REST equivalents, and `merge/cleanup.sh` uses REST everywhere.

Locally: edit files here, commit, push. New web sessions pick up the change.
