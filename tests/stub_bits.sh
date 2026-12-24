#!/bin/sh
# Stand-in for Bits so tests can reach the fallback shell without driving the agent.
# It counts as signed in unless a test creates /data/stub_signed_out.
if [ "$*" = "auth status" ]; then
    [ ! -e /data/stub_signed_out ]
    exit
fi
echo "STUB-BITS args=[$*]"
if [ -n "${DD_API_KEY-}" ] && [ -n "${DD_APP_KEY-}" ]; then
    echo "STUB-BITS got keys, hidden from commands: ${BITS_EXEC_EXCLUDE_ENV-}"
fi
