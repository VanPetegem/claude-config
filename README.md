# claude-config

Global Claude Code config (CLAUDE.md, user skills, settings) for Claude Code on the web.

Cloud environment setup script:

```bash
git clone --depth 1 "https://x-access-token:${CLAUDE_CONFIG_TOKEN}@github.com/VanPetegem/claude-config.git" /tmp/claude-config
/tmp/claude-config/install.sh
```

`CLAUDE_CONFIG_TOKEN` is a fine grained GitHub token with read only Contents access to this repo only.

Locally: edit files here, commit, push. New web sessions pick up the change.

## agent-browser

Cloud sessions get the [agent-browser](https://github.com/vercel-labs/agent-browser) CLI at the version pinned
in `install.sh`, using the preinstalled Chromium. To leave it out of an environment, such as one with
unrestricted network access and production keys, change the last line of its setup script:

```bash
AGENT_BROWSER=off /tmp/claude-config/install.sh
```

On your own computer, install it once:

```bash
npm i -g agent-browser@0.45.1
```

```bash
agent-browser install
```
