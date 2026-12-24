#!/usr/bin/env bash
# One browser terminal: run Bits, then leave the user in a shell.
set -euo pipefail

# shellcheck source=bits-function.sh
source /usr/local/lib/bits_ai/bits-function.sh

cd -- "${BITS_AI_WORKDIR}" 2>/dev/null || cd /data

printf 'Bits AI (config access: %s)\n\n' "${BITS_AI_CONFIG_ACCESS}"

# Keep this script alive if Ctrl+C stops Bits.
trap ':' INT

# Bits' own sign-in screen only offers "copy link", which this web terminal
# cannot do. `bits login` prints the link as text, so use it when signed out.
if bits auth status >/dev/null 2>&1; then
    bits || true
else
    printf 'Not signed in to Datadog. Sites: app.datadoghq.com (US1), us3.datadoghq.com,\n'
    printf 'us5.datadoghq.com, app.datadoghq.eu, ap1.datadoghq.com, ap2.datadoghq.com,\n'
    printf 'uk1.datadoghq.com, or your custom domain.\n'
    site=""
    read -r -p 'Datadog site [app.datadoghq.com]: ' site || true
    printf '\nTriple-click the link below to select all of it, copy it and open it in your\n'
    printf 'browser. The page you land on after signing in will not load. That is expected:\n'
    printf 'copy its address and paste it here. You have 5 minutes.\n\n'
    if bits login --site "${site:-app.datadoghq.com}"; then
        bits || true
    else
        printf '\nSign-in did not finish. To get a new link: bits login --site <your site>\n'
    fi
fi
trap - INT

printf '\nBits exited. You are now in a shell.\n'
printf 'Useful commands: bits, bits login, bits --help\n'
exec bash --rcfile /usr/local/lib/bits_ai/bashrc -i
