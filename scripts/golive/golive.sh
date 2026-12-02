#!/usr/bin/env bash
# golive.sh PR worktree-name : bring the branch up to main, full CI green, then merge_hold.sh (merge + deploy + smoke,
# auto-revert on failure).
#
# The sharded-e2e version of the go-live script (scratchpad golive.sh, 1 Dec). Differences, and nothing else:
#   - e2e.yml is the sharded suite (5 runners side by side, ~15 min instead of ~60): one pass/fail per run as before;
#   - scripts/ci/e2e-already-passed.sh: when a FULL sharded e2e run already passed on exactly this head commit and that
#     commit already contains the current origin/main, e2e is not started again (tests.yml and deps.yml still are);
#   - a passed e2e run counts only if it was the full sharded suite (a specs= run never lets a PR go live);
#   - merge_hold.sh is the copy next to this file (its merge / deploy / smoke / auto-revert steps are unchanged).
# The deploy/smoke/auto-revert part (merge_hold.sh) is a byte-for-byte copy.
#
# Switching over (once):
#   1. Go live with THIS PR using the old scratchpad golive.sh (it runs the old one-runner e2e on this branch; fine).
#   2. From then on run: bash /home/user/NM7-job-search/scripts/golive/golive.sh <PR> <worktree-name>
#      (after `git -C /home/user/NM7-job-search fetch origin main && git -C /home/user/NM7-job-search checkout --detach
#      origin/main`), same arguments as before. A PR branch gets the sharded e2e.yml when it contains the new main,
#      and golive merges main into it first, so every go-live after step 1 is sharded.
#   3. Going back: run the scratchpad golive.sh again (it still works with the sharded e2e.yml: it reads the run's
#      overall result), or revert this PR.
set -u
HERE=$(cd "$(dirname "$0")" && pwd)
SP=${SP:-/tmp/claude-0/-home-user/cb918699-0d08-5229-a867-381ca5d2b47e/scratchpad}; R=NareshMaddela021/NM7
REUSE="$HERE/../ci/e2e-already-passed.sh"
n=$1; W=/home/user/NM7-$2
E2E_SKIP=0
runid() { gh run list -R $R --workflow $1.yml --branch $2 --event workflow_dispatch --limit 10 --json databaseId,headSha -q ".[]|select(.headSha==\"$3\")|.databaseId" | head -1; }
waitci() { # branch sha
  for w in tests e2e deps; do
    if [ $w = e2e ] && [ $E2E_SKIP = 1 ]; then echo "e2e already passed (full, sharded) for ${2:0:7}: not run again"; continue; fi
    id=$(runid $w $1 $2)
    [ -z "$id" ] && { echo "NO $w run for ${2:0:7}"; return 1; }
    until s=$(gh run view $id -R $R --json status,conclusion -q '"\(.status)/\(.conclusion)"') && [ "${s%%/*}" = completed ]; do sleep 60; done
    if [ "$s" != completed/success ]; then
      echo "$w $s (attempt 1); rerunning failed jobs once"; gh run rerun $id -R $R --failed; sleep 30
      until s=$(gh run view $id -R $R --json status,conclusion -q '"\(.status)/\(.conclusion)"') && [ "${s%%/*}" = completed ]; do sleep 60; done
    fi
    echo "$w $s"; [ "$s" = completed/success ] || return 1
    if [ $w = e2e ]; then # the run that passed must be the FULL suite on 5 shards, on a commit that has today's main
      GIT_DIR_FOR_CHECK=$W bash "$REUSE" $1 $2 || { echo "e2e run $id passed but is not a full sharded run on current main"; return 1; }
    fi
  done
}
B=$(gh api repos/$R/pulls/$n --jq .head.ref)
cd $W && git fetch -q origin main $B && git checkout -q $B && git reset -q --hard origin/$B
if git merge-base --is-ancestor origin/main HEAD; then echo "#$n already has latest main"; else
  git merge -q --no-edit origin/main -m "Merge latest main before go-live

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
Claude-Session: https://claude.ai/code/session_01SBaqRLDLwSKFN3nQpCsLVw" || { git merge --abort; echo "STOP: merge conflict on #$n"; exit 3; }
  git push -q origin HEAD:$B; echo "#$n brought up to main: $(git rev-parse --short HEAD)"
  for w in tests.yml e2e.yml deps.yml; do gh workflow run $w -R $R --ref $B; done; sleep 30
fi
H=$(git rev-parse HEAD)
# a full sharded e2e run already passed on this exact commit, and it contains today's main: do not run it again
GIT_DIR_FOR_CHECK=$W bash "$REUSE" $B $H && E2E_SKIP=1
for w in tests e2e deps; do
  [ $w = e2e ] && [ $E2E_SKIP = 1 ] && continue
  if [ -z "$(runid $w $B $H)" ]; then gh workflow run $w.yml -R $R --ref $B; echo "$w started for ${H:0:7}"; sleep 10; fi
done
sleep 20
waitci $B $H || { echo "STOP: CI failed for #$n"; exit 1; }
# Build check (Telugu/Hindi are hidden on nm7.si, so their 150 KB Easy dashboard limit no longer blocks a merge):
# the build must pass; the English sizes are printed so the main bundle stays sensible
cd $W/frontend && ln -sfn /home/user/NM7-job-search/frontend/node_modules node_modules
if npm run -s build >/tmp/build_$n.log 2>&1; then npm run -s budget >$SP/budget_$n.log 2>&1; rm -f node_modules
  grep "me/simple" $SP/budget_$n.log | sed 's/ · Telugu.*//'; echo "main entry (gzip): $(gzip -c $(ls -S dist/assets/index-*.js | head -1) | wc -c | awk '{printf "%.1f KB", $1/1024}')"
else rm -f node_modules; echo "STOP: build failed for #$n"; tail -8 /tmp/build_$n.log; exit 5; fi
cd $SP/mainwt && git fetch -q origin $B main
bash "$HERE/merge_hold.sh" $n:$H:$H; rc=$?
echo "merge_hold exit $rc"; exit $rc
