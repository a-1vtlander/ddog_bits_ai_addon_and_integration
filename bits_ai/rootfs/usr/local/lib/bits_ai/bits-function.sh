#!/usr/bin/env bash
# With config_access=none, chats run with Bits' own local access switched off.
bits() {
    if [[ "${BITS_AI_CONFIG_ACCESS:-}" == "none" ]]; then
        case "${1-}" in
            login | logout | auth | update | help | --help | -h | --version | -v) ;;
            *) set -- --disable-local-access "$@" ;;
        esac
    fi
    command bits "$@"
}
