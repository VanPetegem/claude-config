#!/bin/bash
# Removes worktrees under .claude/worktrees/ and local branches whose PR is merged.
# Skips dirty worktrees, the current checkout, protected branches, and any branch
# whose tip differs from the merged PR head (commits added after the merge).
# Usage: cleanup.sh [--dry-run]   Run from the repo's main checkout.
set -u
dry=0; [ "${1:-}" = "--dry-run" ] && dry=1
run() { if [ $dry = 1 ]; then echo "would: $*"; else "$@" && echo "done: $*"; fi; }

git rev-parse --show-toplevel >/dev/null 2>&1 || { echo "not in a git repo" >&2; exit 1; }
here=$(git rev-parse --show-toplevel)
current=$(git branch --show-current)
git fetch --prune --quiet

# "branch sha" per merged PR
merged=$(gh pr list --state merged --limit 300 --json headRefName,headRefOid \
  --jq '.[] | "\(.headRefName) \(.headRefOid)"') || { echo "gh pr list failed" >&2; exit 1; }
is_merged() { grep -qxF "$1 $(git rev-parse "refs/heads/$1" 2>/dev/null)" <<<"$merged"; }

keep=""  # branches still checked out in a worktree that stays
while IFS=$'\t' read -r path branch; do
  if [ "$path" != "$here" ] && case "$path" in */.claude/worktrees/*) true ;; *) false ;; esac && is_merged "$branch"; then
    if [ -z "$(git -C "$path" status --porcelain)" ]; then
      run git worktree remove "$path" && continue
    else
      echo "skip dirty: $path"
    fi
  fi
  keep="$keep$branch"$'\n'
done < <(git worktree list --porcelain \
  | awk '/^worktree /{p=substr($0,10)} /^branch /{sub("refs/heads/","",$2); print p"\t"$2}')
run git worktree prune

git for-each-ref --format='%(refname:short)' refs/heads | while read -r b; do
  case "$b" in main|master|develop|staging|production|"$current") continue ;; esac
  grep -qxF "$b" <<<"$keep" && continue
  is_merged "$b" || continue
  run git branch -D "$b"
done
