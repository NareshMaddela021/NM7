#!/usr/bin/env bash
# e2e-already-passed.sh <branch> <sha>
#
# Exit 0 ("skip the e2e run, it already passed") ONLY when ALL of these are true:
#   1. an e2e.yml run on <branch> for exactly <sha> (full 40-character commit) finished with conclusion "success";
#   2. it was the FULL sharded suite: its job "e2e result (full, 5 shards)" passed and all 5 jobs
#      "live (shard N/5)" passed (a specs= run is named "e2e result (specs only)" and never counts; runs from before
#      the sharded e2e.yml have no such job and never count);
#   3. <sha> already contains the current origin/main (git merge-base --is-ancestor origin/main <sha>), so the passed
#      run tested this change on top of today's main, not an older main.
# Anything else (no run, still running, failed, cancelled, filtered, main moved on, any API error) exits 1: run the
# full suite. Exit 2 = wrong arguments. It only reads; it never starts or changes a run.
#
# Env: REPO (default NareshMaddela021/NM7), GIT_DIR_FOR_CHECK (a clone of the repo; default: this script's repo).
set -uo pipefail
R=${REPO:-NareshMaddela021/NM7}
B=${1:-}; S=${2:-}
[ -n "$B" ] && [ -n "$S" ] || { echo "usage: $0 <branch> <sha>" >&2; exit 2; }
G=${GIT_DIR_FOR_CHECK:-$(cd "$(dirname "$0")/../.." && pwd)}
say() { echo "e2e-already-passed: $*"; }

# 3. the commit contains the current main (fetched now, not whatever origin/main was last time)
git -C "$G" fetch -q origin main "$B" 2>/dev/null || git -C "$G" fetch -q origin main || { say "NO: cannot fetch origin/main"; exit 1; }
full=$(git -C "$G" rev-parse --verify -q "$S^{commit}") || { say "NO: commit $S not found"; exit 1; }
[ "${#S}" -eq 40 ] && [ "$full" != "$S" ] && { say "NO: $S is not a commit"; exit 1; }
S=$full
if ! git -C "$G" merge-base --is-ancestor origin/main "$S"; then
  say "NO: ${S:0:7} does not contain the current origin/main ($(git -C "$G" rev-parse --short origin/main))"; exit 1
fi

# 1. successful e2e.yml runs for exactly this commit on this branch (newest first)
ids=$(gh api "repos/$R/actions/workflows/e2e.yml/runs?branch=$B&head_sha=$S&status=success&per_page=20" \
  --jq ".workflow_runs[] | select(.head_sha == \"$S\" and .conclusion == \"success\") | .id") || { say "NO: GitHub API error"; exit 1; }
[ -n "$ids" ] || { say "NO: no passed e2e run on $B for ${S:0:7}"; exit 1; }

# 2. one of them ran the full suite on 5 shards, all passed (the latest attempt's jobs)
for id in $ids; do
  jobs=$(gh api "repos/$R/actions/runs/$id/jobs?filter=latest&per_page=100" --jq '.jobs[] | "\(.name)\t\(.conclusion)"') || continue
  grep -qxF "e2e result (full, 5 shards)	success" <<<"$jobs" || continue
  ok=1; for i in 1 2 3 4 5; do grep -qxF "live (shard $i/5)	success" <<<"$jobs" || ok=0; done
  [ "$ok" = 1 ] || continue
  [ "$(grep -c '^live (shard ' <<<"$jobs")" = 5 ] || continue
  say "YES: full sharded e2e run $id passed for ${S:0:7}, which contains origin/main"
  echo "https://github.com/$R/actions/runs/$id"
  exit 0
done
say "NO: no FULL sharded e2e run passed for ${S:0:7} (only filtered/old-style runs)"; exit 1
