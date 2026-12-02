#!/usr/bin/env bash
# Installs the Piston language packages in packages.txt. Piston normally has NO internet (network "sandbox" is
# internal); this script connects it to the outside network only while the packages download, then disconnects it.
# Run from this folder on the runner server: ./install-packages.sh   (again any time to add or update a package)
set -euo pipefail
cd "$(dirname "$0")"
PISTON="$(docker compose ps -q piston)"
[ -n "$PISTON" ] || { echo "Start the runner first: docker compose up -d --build"; exit 1; }
NET_OUT="nm7-runner_front"
curl_in() { docker run --rm --network nm7-runner_sandbox curlimages/curl:8.10.1 -sS --max-time 900 "$@"; }

docker network connect "$NET_OUT" "$PISTON"
trap 'docker network disconnect "$NET_OUT" "$PISTON" >/dev/null 2>&1 || true' EXIT

echo "Packages Piston offers (language, version, installed):"
curl_in http://piston:2000/api/v2/packages | tr '}' '\n' | grep -E 'gcc|java|go"|node|python' || true

grep -vE '^\s*(#|$)' packages.txt | while read -r lang ver; do
  echo "Installing $lang $ver ..."
  curl_in -X POST -H 'Content-Type: application/json' -d "{\"language\":\"$lang\",\"version\":\"$ver\"}" \
    http://piston:2000/api/v2/packages
  echo
done

echo "Installed runtimes:"
curl_in http://piston:2000/api/v2/runtimes
echo
