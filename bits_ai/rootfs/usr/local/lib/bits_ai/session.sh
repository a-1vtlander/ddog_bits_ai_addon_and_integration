#!/usr/bin/env bash
# One browser terminal: run Bits, then leave the user in a shell.
set -euo pipefail

# shellcheck source=bits-function.sh
source /usr/local/lib/bits_ai/bits-function.sh

cd -- "${BITS_AI_WORKDIR}" 2>/dev/null || cd /data

printf 'Bits AI (config access: %s)\n\n' "${BITS_AI_CONFIG_ACCESS}"

# Keep this script alive if Ctrl+C stops Bits.
trap ':' INT

# Browser sign-in redirects to 127.0.0.1, which cannot reach this device, so ask
# for API keys unless keys or an earlier sign-in are already saved.
if [[ -r "${bits_keys_file}" ]] || bits auth status >/dev/null 2>&1 || bits-keys; then
    bits || true
fi
trap - INT

printf '\nBits exited. You are now in a shell.\n'
printf 'Useful commands: bits, bits-keys, bits --help\n'
exec bash --rcfile /usr/local/lib/bits_ai/bashrc -i
