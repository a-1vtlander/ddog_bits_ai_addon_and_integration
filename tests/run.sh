#!/usr/bin/env bash
# Every local check in one command: ./tests/run.sh
# Needs Docker and python3; uses no Home Assistant and no Datadog account.
set -euo pipefail
cd "$(dirname "$0")/.."

if ! docker info >/dev/null 2>&1; then
    echo "Docker is not running" >&2
    exit 1
fi

lib=bits_ai/rootfs/usr/local/lib/bits_ai

echo "== shellcheck"
docker run --rm -v "$PWD:/mnt:ro" koalaman/shellcheck:stable -x -P SCRIPTDIR \
    tests/run.sh tests/probe.sh tests/stub_bits.sh \
    "$lib"/confine-ro "$lib"/confine-rw "$lib"/confine-none \
    "$lib"/session.sh "$lib"/bits-function.sh "$lib"/bashrc \
    bits_ai/rootfs/usr/local/bin/bits-keys \
    bits_ai/rootfs/etc/s6-overlay/s6-rc.d/*/run

echo "shellcheck passed"

echo "== AppArmor profile compiles"
docker build --progress=plain -t bits_ai:apparmor-parser - <<'DOCKERFILE'
FROM debian:trixie-slim
RUN apt-get update && apt-get install -y --no-install-recommends apparmor && rm -rf /var/lib/apt/lists/*
DOCKERFILE
docker run --rm -v "$PWD/bits_ai/apparmor.txt:/apparmor.txt:ro" bits_ai:apparmor-parser \
    apparmor_parser --skip-kernel-load --skip-cache --skip-read-cache /apparmor.txt
echo "AppArmor profile compiled (not enforced: that needs a host with AppArmor)"

echo "== build image"
version="$(sed -n 's/^version: *"\{0,1\}\([^"]*\)"\{0,1\}$/\1/p' bits_ai/config.yaml)"
docker build --progress=plain --build-arg BUILD_VERSION="$version" -t bits_ai:test bits_ai

echo "== container tests"
python3 -u -m unittest discover -s tests -v
