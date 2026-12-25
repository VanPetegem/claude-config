---
name: issue
description: "Implement a GitHub issue end to end: own branch and worktree, tests, verification, PR. Use for /issue <number|url>, or work on #N, pick up issue N. Never merges."
argument-hint: "<issue number or URL> [extra notes]"
---

# Issue to PR

Input: `$ARGUMENTS` (an issue number or URL, optionally followed by notes from the user). Several numbers mean one PR per issue unless the notes say to batch them.

## 1. Understand

- `gh issue view <N> --comments`. Read every spec, plan or file the issue links.
- Name the size tier from the global CLAUDE.md in one line and follow it.
- Medium and Large: if the issue or a linked spec already covers goal, behaviour, edge cases and tests, treat it as the approved spec. Otherwise run the brainstorm and spec steps from CLAUDE.md and wait for approval before building.
- If the issue is ambiguous, contradicts the code, or bundles unrelated concerns, ask before writing code. Propose a split rather than guessing.

## 2. Isolate

- Already in a worktree on a fresh branch for this issue: use it.
- Otherwise call `EnterWorktree` with name `<N>-<short-slug>`, based on `origin/main`.
- Then do the repo's worktree setup exactly as its CLAUDE.md, AGENTS.md or CONTRIBUTING.md describes (env file copies, ports, per worktree stacks).
- Run every git command from inside the worktree. Never `cd` into the main checkout and never `git -C` it.

## 3. Build

- Test first where a test fits.
- One concern per PR. Anything found out of scope becomes a new issue (`gh issue create`), not part of this diff.
- If the diff passes about 400 changed lines (excluding lockfiles and generated code), stop and propose a split.
- Run the repo's full verification gate. If the repo has a `verify-*` or similar skill, use it. UI changes get a real browser check.

## 4. Ship

- Commit, push, `gh pr create` without asking. No Claude attribution in commits or PR text.
- PR body:
  - `Closes #<N>`
  - What changed and why, in a few lines
  - Verification: commands run and their results
  - Screenshots, only when the change is visible and seeing it helps the reviewer (see below). Most PRs need none; never add one just to have one.
  - **What to check on staging:** 1 to 5 concrete clicks or URLs a human can test in two minutes
- Screenshots in the PR body, one to three, sized to what changed:
  - `gh` 2.99.0 or newer with `gh pr` available: `gh pr edit <N> --attach '<path>#<alt text>'`.
  - Otherwise (cloud sessions, where `gh pr` is blocked): commit them to `pr-screenshots/` on the PR branch, `git rm` them in the next commit, and push both together so CI runs once. Link by the first commit's full SHA: `![alt text](https://github.com/<owner>/<repo>/blob/<sha>/pr-screenshots/<file>.png?raw=true)`. Only when the PR will be squash merged, or the images stay in the base branch's history.
  - Never show real user data, tokens or private URLs.
- Reply with the PR URL and one line per open question. Do not merge; `/merge` does that.
