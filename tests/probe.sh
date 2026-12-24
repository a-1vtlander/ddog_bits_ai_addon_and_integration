#!/usr/bin/env bash
# Runs inside the web terminal and reports what that session can see and do.
# $1 is the Supervisor token reversed, so the token itself is never typed.
token="$(printf '%s' "$1" | rev)"

yes_no() {
    if "$@" >/dev/null 2>&1; then echo yes; else echo no; fi
}
append() {
    printf '# probe\n' >>"$1"
}

echo "uid=$(id -u)"
echo "home=$HOME"
echo "config_dir=$BITS_CONFIG_DIR"
echo "no_new_privs=$(awk '/^NoNewPrivs/ {print $2}' /proc/self/status)"
echo "cap_eff=$(awk '/^CapEff/ {print $2}' /proc/self/status)"
echo "read_config=$(yes_no cat /homeassistant/configuration.yaml)"
echo "read_auth=$(yes_no cat /homeassistant/.storage/auth)"
echo "edit_config=$(yes_no append /homeassistant/configuration.yaml)"
echo "new_file=$(yes_no touch /homeassistant/probe_new)"
echo "token_env=${SUPERVISOR_TOKEN:+SUPERVISOR}${HASSIO_TOKEN:+HASSIO}"
echo "token_files=$(grep -rlsF -- "$token" /run /etc /tmp /data /var /proc/[0-9]*/environ 2>/dev/null |
    grep -v '^/proc/' | tr '\n' ' ')"
echo "ha=$(command -v ha)"
echo "PROBE_END"
