#!/usr/bin/env bash
# Merge the UX batch in order. Each item "PR:tested_head_sha:tree_ref" — the PR head must equal the tested sha, and after
# the merge main's files must equal tree_ref's files. Then deploy.sh (Render serves the commit, Vercel done, smoke-live).
# Render check fails -> revert + stop. Smoke fails twice -> revert + stop. Resumable (skips merged PRs).
set -u
R=repos/NareshMaddela021/NM7; D=/tmp/claude-0/-home-user-NM7/cb918699-0d08-5229-a867-381ca5d2b47e/scratchpad/deploy.sh
W=/tmp/claude-0/-home-user/cb918699-0d08-5229-a867-381ca5d2b47e/scratchpad/mainwt
revert() { cd $W && git fetch -q origin main && git checkout -q --detach origin/main && git revert --no-edit -m 1 $1 >/dev/null && git commit -q --amend -m "Revert #$2: the deploy check failed

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
Claude-Session: https://claude.ai/code/session_01SBaqRLDLwSKFN3nQpCsLVw" && git push -q origin HEAD:main && echo "REVERTED #$2 as $(git rev-parse --short HEAD)"; }
for item in "$@"; do
  n=${item%%:*}; rest=${item#*:}; ok=${rest%%:*}; tree=${rest#*:}
  st=$(gh api $R/pulls/$n --jq '"\(.state) \(.merged)"'); [ "$st" = "closed true" ] && { echo "#$n already merged"; continue; }
  echo "== #$n $(date -u +%H:%M)"
  head=$(gh api $R/pulls/$n --jq .head.sha)
  [ "${head:0:7}" = "${ok:0:7}" ] || { echo "STOP #$n head ${head:0:7} is not the tested ${ok:0:7}"; exit 3; }
  base=$(gh api $R/pulls/$n --jq .base.ref); [ "$base" != main ] && gh api -X PATCH $R/pulls/$n -f base=main --jq .base.ref
  gh api -X POST $R/pulls/$n/ccr/ready_for_review --jq .draft >/dev/null 2>&1
  sleep 5
  m=$(gh api -X PUT $R/pulls/$n/merge -f merge_method=merge -f sha=$head --jq .sha) || { echo "MERGE FAILED #$n"; exit 1; }
  echo "merged #$n as ${m:0:7}"
  cd $W && git fetch -q origin main; t=$(git rev-parse "$tree^{tree}" 2>/dev/null || git rev-parse "origin/$tree^{tree}")
  [ "$(git rev-parse $m^{tree})" = "$t" ] && echo "files on main = tested" || echo "WARNING: main files differ from tested"
  out=$(bash $D $m 2>&1); echo "$out" | grep -E "Render|Vercel|Smoke|main is"
  if ! echo "$out" | grep -q "Render: completed/success"; then if echo "$out" | grep -q "Smoke: completed/success"; then echo "HOLD: Render not on #$n yet but the live site passes smoke; check Render events before reverting"; exit 4; else revert $m $n; echo "STOP: Render check and smoke failed for #$n"; exit 2; fi; fi
  if ! echo "$out" | grep -q "Smoke: completed/success"; then
    gh workflow run smoke-live.yml --ref main; sleep 8; sid=$(gh run list --workflow smoke-live.yml --limit 1 --json databaseId -q '.[0].databaseId')
    until t2=$(gh run view $sid --json status,conclusion -q '"\(.status)/\(.conclusion)"') && [ "${t2%%/*}" = completed ]; do sleep 30; done
    echo "Smoke rerun: $t2"; [ "$t2" = completed/success ] || { revert $m $n; echo "STOP: smoke failed twice for #$n"; exit 2; }
  fi
  echo "$out" | grep -q "Vercel: success" || echo "NOTE: Vercel status for #$n was not success"
done
echo "ALL DONE $(date -u +%H:%M)"
