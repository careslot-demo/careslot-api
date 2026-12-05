#!/usr/bin/env bash
# Start an image on the CI runner and check it really works before we promote it.
#
# usage: scripts/smoke_test.sh <image-ref> [expected-git-sha]
#
# Needs DATABASE_URL and SECRET_KEY in the environment (the workflow sets them
# from the GitHub environment). The container uses the host network so it can
# reach the job's PostgreSQL service on localhost.
set -euo pipefail

IMAGE_REF="$1"
EXPECTED_SHA="${2:-}"
NAME=careslot-smoke

: "${DATABASE_URL:?DATABASE_URL is not set}"
: "${SECRET_KEY:?SECRET_KEY is not set for this environment}"

# Spec R9: the image must say which commit it was built from.
LABEL_SHA=$(docker inspect --format '{{ index .Config.Labels "org.opencontainers.image.revision" }}' "$IMAGE_REF")
if [[ -n "$EXPECTED_SHA" && "$LABEL_SHA" != "$EXPECTED_SHA" ]]; then
  echo "::error::Image revision label is '$LABEL_SHA', expected '$EXPECTED_SHA'"
  exit 1
fi
EXPECTED_SHA="${EXPECTED_SHA:-$LABEL_SHA}"

cleanup() {
  echo "--- container logs ---"
  docker logs "$NAME" 2>&1 | tail -n 30 || true
  docker rm -f "$NAME" >/dev/null 2>&1 || true
}
trap cleanup EXIT

# -e VAR (no value) passes the value through without putting it on the command line
docker run -d --name "$NAME" --network host \
  -e APP_ENV -e SECRET_KEY -e DATABASE_URL \
  "$IMAGE_REF" >/dev/null

echo "Waiting for Docker HEALTHCHECK..."
status=starting
for _ in $(seq 1 30); do
  status=$(docker inspect --format '{{ .State.Health.Status }}' "$NAME")
  running=$(docker inspect --format '{{ .State.Running }}' "$NAME")
  [[ "$status" == "healthy" ]] && break
  if [[ "$status" == "unhealthy" || "$running" != "true" ]]; then
    echo "::error::Container is $status (running=$running)"
    exit 1
  fi
  sleep 2
done
[[ "$status" == "healthy" ]] || { echo "::error::Timed out waiting for healthy"; exit 1; }

version=$(curl -fsS http://127.0.0.1:8000/health | jq -r .version)
if [[ "$version" != "$EXPECTED_SHA" ]]; then
  echo "::error::/health reports version '$version', expected '$EXPECTED_SHA'"
  exit 1
fi

curl -fsS http://127.0.0.1:8000/ready
echo
echo "Smoke test passed: $IMAGE_REF is healthy and running commit $EXPECTED_SHA"
