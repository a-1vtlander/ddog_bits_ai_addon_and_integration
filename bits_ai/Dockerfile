ARG BITS_VERSION=v0.0.18

FROM golang:1.27.5-trixie AS build
ARG BITS_VERSION
# Commit behind BITS_VERSION; the build fails if the tag has been moved.
ARG BITS_COMMIT=02bf823160c9529aeb1790db0d9f343044aa0d7c
# Keep parallelism low so the build fits on a 4 GB device. -v lists each package
# as it compiles, so a slow build can be told apart from a stuck one.
ENV GOTOOLCHAIN=local GOMAXPROCS=2 GOFLAGS="-p=2 -v"

WORKDIR /src
RUN set -eux; \
    echo "=== bits_ai 1/4: download Bits CLI ${BITS_VERSION}"; \
    git clone --depth 1 --branch "${BITS_VERSION}" https://github.com/datadog-labs/bits-cli.git .; \
    test "$(git rev-parse HEAD)" = "${BITS_COMMIT}"
RUN set -eux; \
    echo "=== bits_ai 2/4: compile Bits CLI (several minutes on small devices)"; \
    uname -m; nproc; grep -E '^(MemTotal|MemAvailable|SwapFree)' /proc/meminfo; df -h /; \
    BUILD_LIBEXEC=0 VERSION="${BITS_VERSION#v}" BUILD_DIR=/out ./scripts/build.sh "linux/$(go env GOARCH)"; \
    mv /out/linux-*/bin/bits /out/bits; \
    ls -l /out/bits; \
    go clean -cache -modcache


FROM ghcr.io/home-assistant/base-debian:trixie-2026.11.1

ARG BITS_VERSION
ARG TTYD_VERSION=1.7.7
ARG TTYD_SHA256_ARM64=b38acadd89d1d396a0f5649aa52c539edbad07f4bc7348b27b4f4b7219dd4165
ARG TTYD_SHA256_AMD64=8a217c968aba172e0dbf3f34447218dc015bc4d5e59bf51db2f2cd12b7be4f55
ARG HA_CLI_VERSION=6.2.0
ARG HA_CLI_SHA256_ARM64=3ab09aeb4d11b359759ce298133de509eeba7e8a02193256652c3e1d6934480f
ARG HA_CLI_SHA256_AMD64=ab21ef90a4f3b1f3425a81f10555b87cb94aa6ddc00651924af02f82dd0898a6

# The terminal session runs as the unprivileged "bits" user.
RUN set -eux; \
    echo "=== bits_ai 3/4: install system packages"; \
    apt-get update; \
    apt-get install -y --no-install-recommends busybox git less nano nginx; \
    rm -rf /var/lib/apt/lists/*; \
    useradd --uid 65532 --user-group --home-dir /data --no-create-home --shell /bin/bash bits

# Debian has no ttyd package in stable, so use the pinned upstream static binary.
RUN set -eux; \
    echo "=== bits_ai 4/4: download and verify ttyd ${TTYD_VERSION} and ha ${HA_CLI_VERSION}"; \
    case "$(dpkg --print-architecture)" in \
        arm64) arch=aarch64 ha_arch=aarch64 ttyd_sha="${TTYD_SHA256_ARM64}" ha_sha="${HA_CLI_SHA256_ARM64}" ;; \
        amd64) arch=x86_64 ha_arch=amd64 ttyd_sha="${TTYD_SHA256_AMD64}" ha_sha="${HA_CLI_SHA256_AMD64}" ;; \
        *) echo "Unsupported architecture"; exit 1 ;; \
    esac \
    && mkdir -p /usr/local/lib/bits_ai/host-tools \
    && curl -fsSL -o /usr/local/bin/ttyd \
        "https://github.com/tsl0922/ttyd/releases/download/${TTYD_VERSION}/ttyd.${arch}" \
    && curl -fsSL -o /usr/local/lib/bits_ai/host-tools/ha \
        "https://github.com/home-assistant/cli/releases/download/${HA_CLI_VERSION}/ha_${ha_arch}" \
    && echo "${ttyd_sha}  /usr/local/bin/ttyd" | sha256sum -c - \
    && echo "${ha_sha}  /usr/local/lib/bits_ai/host-tools/ha" | sha256sum -c - \
    && chmod 0755 /usr/local/bin/ttyd /usr/local/lib/bits_ai/host-tools/ha

COPY --from=build /out/bits /usr/local/bin/bits
COPY rootfs /

RUN chmod 0755 /usr/local/bin/bits \
    /usr/local/bin/bits-keys \
    /usr/local/lib/bits_ai/confine-* \
    /usr/local/lib/bits_ai/session.sh \
    /etc/s6-overlay/s6-rc.d/*/run

# Declared last: the version changes every release and would otherwise discard the
# cached layers above, making each update repeat the slow steps.
ARG BUILD_VERSION=dev
ENV BITS_AI_ADDON_VERSION="${BUILD_VERSION}" \
    BITS_AI_BITS_VERSION="${BITS_VERSION#v}"
