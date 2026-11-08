# claude-config

Global Claude Code config (CLAUDE.md, user skills, settings) for Claude Code on the web.

Cloud environment setup script:

```bash
git clone --depth 1 "https://x-access-token:${CLAUDE_CONFIG_TOKEN}@github.com/VanPetegem/claude-config.git" /tmp/claude-config
/tmp/claude-config/install.sh
```

`CLAUDE_CONFIG_TOKEN` is a fine grained GitHub token with read only Contents access to this repo only.

Locally: edit files here, commit, push. New web sessions pick up the change.
