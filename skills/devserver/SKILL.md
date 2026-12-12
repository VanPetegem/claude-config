---
name: devserver
description: "Run the full app locally for manual checking: free ports, install deps, start all services, seed data, hand over URLs. Use for /devserver, run it locally, spin it up, or let me check it."
---

# Devserver

Goal: a fully working local app the user can open and click through, not just a passing test run.

## Run it

1. **Find how this repo runs.** Read README, CLAUDE.md, `package.json` scripts, `Makefile`,
   `docker-compose*.yml`, `Procfile`, `.env.example`. List every service the app needs (database,
   cache, backend, frontend, workers, emulators). Use the repo's own dev command when one exists.
2. **Clean up first.** For each port, run `lsof -i :PORT`. Kill stale processes from earlier
   sessions (dev servers, old worktrees). If a process is not clearly ours, ask before killing it.
3. **Prepare the environment.**
   - Install dependencies with the repo's package manager (lockfile decides: pnpm, npm, yarn, bun, uv, poetry).
   - Check `.env` exists with every key from `.env.example`. Never invent secrets; list missing ones for the user.
   - Start backing services (`docker compose up -d` or equivalent) and wait until healthy.
   - Run pending migrations against the local database only.
   - Seed data, dated for today when the app is date sensitive, so every screen has realistic content.
4. **Start the app** with `run_in_background`, so it keeps running after this turn. Start each
   service on its expected port; if a port is taken after cleanup, stop and report instead of
   silently using another one.
5. **Confirm it works.** Fetch each URL and check for a 200, then open the main pages in a browser
   (desktop and mobile widths) and check the console and server logs for errors, hydration
   warnings and 500s. Fix environment problems (missing install, stale build, wrong seed). Report
   code bugs to the user instead of fixing them silently.
6. **Hand over.** Reply with:
   - URLs for each service, plus login credentials for seeded users.
   - What to check: the pages or flows touched by the current branch, if any.
   - Known issues found in step 5.
   - How to stop it (process IDs or the stop command).

## Rules

- Local only. Never point at production databases, real payment keys or live email sending; use
  test modes or sandboxes, and say which ones are active.
- After dependency changes or compile errors, restart the server instead of trusting hot reload.
- In a worktree, install real dependencies there; do not symlink `node_modules` from another checkout.
- Leave the app running when done. Do not stop it unless the user asks.
