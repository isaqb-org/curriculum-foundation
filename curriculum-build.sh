#!/bin/sh
# Build an iSAQB curriculum via the prebuilt builder image. Renders into ./build.
#   ./curriculum-build.sh              # all languages x formats
#   ./curriculum-build.sh pdf DE       # single format + language
#   ./curriculum-build.sh pdf DE REMARKS
set -eu

IMAGE="ghcr.io/isaqb-org/curriculum-builder:2026.4-rev0"
DIGEST="sha256:4099b841abbda739a5abac51f80ee77732c7ac269e6d3d85619e250487588886"

REPO_ROOT=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)

ref="$IMAGE"
[ -n "$DIGEST" ] && ref="${IMAGE}@${DIGEST}"

CURRICULUM_FILE=""; LANGUAGES=""; SUFFIX_TAGS=""; PREPRESS=""
if [ -f "$REPO_ROOT/build.config" ]; then
  # shellcheck disable=SC1091
  . "$REPO_ROOT/build.config"
fi

# Only in this repository: interactive comparison 2025.1 -> 2027.1 (full and HTML builds).
# Needs Python 3. Without it, local builds skip the page; CI builds fail.
case "${1:-html}" in
  html)
    if [ -n "${CI:-}" ] || command -v python3 >/dev/null 2>&1; then
      (cd "$REPO_ROOT" && python3 documentation/tools/changes-page/build.py)
    else
      echo "Python 3 not found: skipping build/changes-2025-2027.html" >&2
    fi ;;
esac

docker pull "$ref" >/dev/null

docker run --rm \
  -u "$(id -u):$(id -g)" \
  -v "$REPO_ROOT:/project" \
  -w /project \
  -e "CURRICULUM_FILE=${CURRICULUM_FILE:-}" \
  -e "LANGUAGES=${LANGUAGES:-}" \
  -e "SUFFIX_TAGS=${SUFFIX_TAGS:-}" \
  -e "PREPRESS=${PREPRESS:-}" \
  -e "RELEASE_VERSION=${RELEASE_VERSION:-LocalBuild}" \
  "$ref" "$@"

echo "Done. Output in $REPO_ROOT/build/"
