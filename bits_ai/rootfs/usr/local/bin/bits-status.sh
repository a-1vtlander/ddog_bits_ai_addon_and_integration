#!/usr/bin/env bash
set -euo pipefail

source /usr/lib/bashio/bashio.sh

mkdir -p /run/bits_ai_status
cat > /run/bits_ai_status/index.json <<JSON
{"addon":"bits_ai","status":"running","version":"$(bashio::addon.version)"}
JSON

exec busybox httpd -f -p 0.0.0.0:8098 -h /run/bits_ai_status
