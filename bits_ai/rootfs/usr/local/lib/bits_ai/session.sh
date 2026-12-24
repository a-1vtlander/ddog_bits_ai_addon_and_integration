#!/usr/bin/env bash
# One browser terminal: run Bits, then leave the user in a shell.
set -euo pipefail

# shellcheck source=bits-function.sh
source /usr/local/lib/bits_ai/bits-function.sh

cd -- "${BITS_AI_WORKDIR}" 2>/dev/null || cd /data

printf 'Bits AI (config access: %s)\n' "${BITS_AI_CONFIG_ACCESS}"
printf 'To sign in, open the link Bits prints. If the browser then fails to load a\n'
printf '127.0.0.1 page, copy its full address and paste it here.\n\n'

# Keep this script alive if Ctrl+C stops Bits.
trap ':' INT
bits || true
trap - INT

printf '\nBits exited. You are now in a shell.\n'
printf 'Useful commands: bits, bits login, bits --help\n'
exec bash --rcfile /usr/local/lib/bits_ai/bashrc -i
