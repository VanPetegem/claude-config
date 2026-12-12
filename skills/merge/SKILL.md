---
name: merge
description: "Review, gate, squash merge and clean up a PR: code review, fix findings, wait for CI, watch deploy, prune worktrees. Use for /merge <PR>, or review and merge PR N."
argument-hint: "<PR number or URL> [notes]"
---

# Review and merge

Input: `$ARGUMENTS` (a PR number or URL, optionally with notes). For a URL in another repo, pass `--repo <owner/name>` to every `gh` call.

## 1. Inspect

`gh pr view <N> --json number,title,state,isDraft,baseRefName,headRefName,mergeable,additions,deletions,files,body`

Stop and report if it is closed, draft, or has conflicts you cannot resolve cleanly.

## 2. Review

- Run the `code-review` skill on the PR.
- Fix real findings on the PR branch: in its existing worktree (`git worktree list`) if there is one, otherwise `git worktree add .claude/worktrees/<branch> <branch>`. Push the fixes.
- Make sure the body has a **What to check on staging** list. Add one if missing.

## 3. Gate

Merge without asking unless one of these holds. Then stop, summarize the risk in a few lines, and wait for the user:

- More than about 800 changed lines, excluding lockfiles and generated code
- Touches migrations or schema, auth or permissions, secrets, or CI or deploy config
- A review finding is unresolved, or a fix changed behavior beyond the PR's stated scope

## 4. CI

- If the repo's docs say this kind of PR runs no CI (a local merge gate instead), run that gate on the PR branch, quote its result, and treat a failure like a CI failure below. A skipped or missing check proves nothing.
- Otherwise `gh pr checks <N> --watch --fail-fast`. Do not put `sleep` in front of it.
- On failure: read the logs (`gh run view <id> --log-failed`), fix on the branch, and re-run. After 2 failed rounds, stop and report.

## 5. Merge

- First, open PRs based on this branch (`gh pr list --base <headRefName>`): retarget each to the base with `gh pr edit <M> --base <base>` before merging. Deleting the branch closes any PR still based on it, and a PR whose base is gone can't be reopened. Tell the user each one needs a rebase.
- Then `gh pr merge <N> --squash --delete-branch`, unless the repo disables squash or its docs say otherwise.
- Release tags, version bumps or changelogs only if the repo docs require them for this kind of change.

## 6. Deploy

If a workflow runs on push to the base branch, find it with `gh run list --branch <base> --limit 3`. Watch it with `gh run watch <id> --exit-status` in the background and report the result. On failure, read the log and report the cause. Do not hot fix main without the user.

## 7. Clean up

- If this session is inside the merged PR's worktree, leave it first with `ExitWorktree`.
- Do any per worktree teardown the repo docs require, such as stopping a local stack.
- Run `~/.claude/skills/merge/cleanup.sh` from the main checkout. It removes only clean worktrees under `.claude/worktrees/` and local branches whose tip matches a merged PR. Use `--dry-run` to preview.
- If the main checkout is on the base branch and clean, `git pull --ff-only`. Otherwise skip that and say why.
- If the isolation guard refuses cleanup, tell the user to run `! ~/.claude/skills/merge/cleanup.sh` from the main checkout.

## Report

A few lines: merged PR, findings fixed, CI result, deploy result, what was cleaned up, and the staging checklist.
