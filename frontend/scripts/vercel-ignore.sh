#!/bin/sh
# Vercel "Ignored Build Step" (vercel.json ignoreCommand): exit 0 skips the build, exit 1 builds.
# Production (main) always builds. Preview builds (draft PR pushes) are skipped to save build minutes: the go-live
# checks run on GitHub Actions and on production, not on Vercel previews. A commit whose message contains
# [preview] still gets a preview build when one is wanted.
if [ "${VERCEL_ENV:-}" = "production" ]; then echo "Production deploy: building"; exit 1; fi
case "${VERCEL_GIT_COMMIT_MESSAGE:-}" in
  *"[preview]"*) echo "Preview asked for with [preview]: building"; exit 1 ;;
esac
echo "Preview build skipped (only main builds; add [preview] to a commit message to build one)"
exit 0
