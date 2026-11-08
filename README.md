# claude-config

Global Claude Code config (CLAUDE.md, user skills, settings, Svelte plugin) for Claude Code on the web and locally.

## Cloud sessions

Setup scripts can't clone this private repo: they run without GitHub credentials and before
environment variables are set. So `cloud-setup.sh` embeds the config instead.

1. Run `tools/build-cloud-setup.sh` after changing the config, then commit `cloud-setup.sh`.
2. On claude.ai/code, open the environment selector under the message box, hover your environment,
   click its settings icon, open **Setup script**, choose `cloud-setup.sh`, and **Save changes**.
3. Upload the large skills on claude.ai (Settings > Skills), one zip per folder:
   `playwright-best-practices`, `ui-craft`, `ui-ux-pro-max`, `vitest`. They don't fit the 64 KB script limit.
4. Start a new session and run `/context`: `/root/.claude/CLAUDE.md` should be listed.

## Locally

Run `./install.sh`. It copies CLAUDE.md, skills and settings into `~/.claude` and installs the
Svelte plugin (`sveltejs/ai-tools`) plus `svelte-language-server`.
