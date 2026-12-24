#!/usr/bin/env bash
# Chats use the keys saved by bits-keys. With config_access=none they also run
# with Bits' own local access switched off.
bits_keys_file="${HOME}/.bits-ai/api-keys"

bits() {
    case "${1-}" in
        login | logout | auth | update | help | --help | -h | --version | -v)
            command bits "$@"
            return
            ;;
    esac
    if [[ "${BITS_AI_CONFIG_ACCESS:-}" == "none" ]]; then
        set -- --disable-local-access "$@"
    fi
    if [[ -r "${bits_keys_file}" ]]; then
        local site api_key app_key
        {
            read -r site
            read -r api_key
            read -r app_key
        } <"${bits_keys_file}"
        # The last setting stops the commands Bits runs from inheriting the keys.
        DD_API_KEY="${api_key}" DD_APP_KEY="${app_key}" \
            BITS_EXEC_EXCLUDE_ENV=DD_API_KEY,DD_APP_KEY \
            command bits --auth api-key --site "${site}" "$@"
        return
    fi
    command bits "$@"
}
