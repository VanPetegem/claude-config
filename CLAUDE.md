## Process by size

Pick the lightest tier that fits and name it in one line before starting. If a task turns out
bigger than its tier, stop and move up.

| Tier   | Signals                                                                               | Process                                                                                                                                                   |
| ------ | ------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Small  | Bug fix, copy or config change, under ~100 changed lines, no schema, no new screen    | No spec or plan. Test first where a test fits, implement inline, self-review the diff.                                                                    |
| Medium | One feature slice across several files, no schema or security change                 | Brainstorm in chat, then a short spec in chat the user approves. Plan only above ~5 tasks. Inline or one implementer; one `/code-review` at the end.       |
| Large  | Schema or migration, security, audit trail, new workflow, change across several areas | Brainstorm, spec file the user approves, decisions in the living doc, plan file, subagent implementers; one final branch review on opus (no per task reviews).|

## Brainstorm and spec (Medium and Large)

Never skip this; it is where most of the value is.

1. Read the relevant code first, then ask clarifying questions one at a time, multiple choice where possible.
2. Propose 2 or 3 approaches with trade-offs and a recommendation.
3. Write the spec: goal, non-goals, user-visible behaviour, data and interface changes, edge cases,
   tests. Large: save it as a file in the repo. Medium: keep it in chat.
4. Wait for explicit approval before writing code.

Plans name files, interfaces and tests; they contain full code only for tasks a Haiku implementer
gets.

## Always, at every tier

- **Verify before claiming done.** Run the repo's full verification gate (tests, types, lint, build)
  and quote the result. No "should work" claims without output.
- **Debug from evidence.** Reproduce and find the root cause before changing code; no guess fixes.
- **Review in a fresh context.** Reviews of Medium and Large work run in a subagent or
  `/code-review`, never as self-review in the implementing context. Run `/code-review` at
  `medium` by default; use `high` only for diffs touching schema, migrations, auth or security.
- **Security comes from CI, not from trust in the model.** The user does not read every line, so
  each repo needs CI with lint, type checks, tests and security scans (dependency audit, secret
  scan, static analysis). If a repo lacks any of these, say so and offer to add it. Never weaken or
  skip a CI check to get green.
- **Isolate feature work.** Medium and Large work on its own branch or worktree, never on the
  default branch.
- **Parallel sessions.** Before changing anything, create your own worktree and branch. Check open
  PRs and `git worktree list` first; never commit or push to a branch another session may use.
  In Claude Code on the web the container is already isolated and the session is assigned its own
  branch: work on that branch, skip the worktree. Only `gh api` (REST) works there; `gh pr` and
  `gh issue` are refused, and the `merge` and `issue` skills list the REST equivalents.
- **Propose before fixing.** When diagnosing a production bug, propose the fix and wait for
  approval before implementing.
- **Reproduce CI failures locally.** Run the exact failing test with CI's command and find the root
  cause before pushing a fix.
- **Lightest setup path.** Prefer local scope for MCP servers and API keys; never commit keys or
  open a PR just to add an MCP. Install skills with `npx skills add`, not by copying files.

## Dev server

- Before starting one, check the port (`lsof -i :PORT`) and kill stale processes so it runs on
  the expected port.
- After adding dependencies, run the install. After dependency changes or compile errors, restart
  the server instead of relying on hot reload.
- Check the UI in a browser (desktop and mobile widths, console clean) before code review, not after.

## Subagent models and effort

Every subagent dispatch sets `model` and `effort` explicitly. Never use `fable`: Opus 5.5 is stronger for every role. A repo's own table overrides this one.
If a Haiku implementer stalls, move the task one row down instead of retrying.

| Work                                                                   | Model    | Effort   |
| ---------------------------------------------------------------------- | -------- | -------- |
| Plan contains the full code, single-file fix, rename, read-only search | `haiku`  | `high`   |
| Simple, but with tests to write or several files of the same shape     | `haiku`  | `xhigh`  |
| Multi-file implementation, prose-only spec, debugging                  | `sonnet` | `high`   |
| Combined spec and code review of a task diff                           | `sonnet` | `high`   |
| Re-review of a small fix                                               | `sonnet` | `medium` |
| New domain rules, state transitions, schema or migrations, security    | `sonnet` | `xhigh`  |
| Combined review of a diff touching schema, migrations or security      | `sonnet` | `xhigh`  |
| Final branch review, architecture, fix-loop escalation                 | `opus`   | `high`   |
