#!/usr/bin/env bash
set -euo pipefail

source /usr/lib/bashio/bashio.sh

export HOME=/data
mkdir -p /data

working_dir="$(bashio::config 'working_dir')"
config_access="$(bashio::config 'config_access')"
seed_agents_md="$(bashio::config 'seed_agents_md')"
host_tools="$(bashio::config 'host_tools')"
ha_api="$(bashio::config 'ha_api')"

if [[ "$host_tools" != "true" && "$ha_api" != "true" ]]; then
  unset SUPERVISOR_TOKEN || true
fi

if [[ "$seed_agents_md" == "true" && ! -f /homeassistant/AGENTS.md ]]; then
  cp /usr/share/bits_ai/AGENTS.md.template /homeassistant/AGENTS.md 2>/dev/null || true
fi

case "$config_access" in
  ro)
    mount -o remount,ro /homeassistant >/dev/null 2>&1 || true
    ;;
  rw)
    # UNVERIFIED: container remount support for /homeassistant — test: set config_access=rw and create a file under /homeassistant
    mount -o remount,rw /homeassistant >/dev/null 2>&1 || true
    ;;
  none)
    # UNVERIFIED: strict no-access mode for /homeassistant with static add-on mounts — test: verify bits cannot read /homeassistant files
    mount -o remount,ro /homeassistant >/dev/null 2>&1 || true
    if [[ "$working_dir" == "/homeassistant" ]]; then
      working_dir="/data"
    fi
    ;;
  *)
    bashio::log.warning "Unknown config_access '$config_access'; continuing without remount"
    ;;
esac

if [[ -z "$working_dir" || ! -d "$working_dir" ]]; then
  bashio::log.warning "Configured working_dir '$working_dir' is missing; falling back to /homeassistant"
  working_dir="/homeassistant"
fi

cd "$working_dir"

printf 'Bits AI add-on started\n'
printf 'bits version: '
bits --version || true
printf 'Sign in hint: run bits login if needed.\n'
printf 'Type exit to leave Bits and drop to a shell.\n\n'

bits || true

printf '\nBits exited. You are now in an interactive shell.\n'
printf 'Useful commands: bits, bits --help, pwd, ls\n'
exec /bin/bash -l
