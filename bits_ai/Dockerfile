ARG BUILD_FROM

FROM golang:1.27.5-bookworm AS build
ARG BITS_VERSION=v0.0.18
ARG TARGETARCH

RUN apt-get update \
    && apt-get install -y --no-install-recommends ca-certificates git \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /src
RUN git clone --depth 1 --branch "${BITS_VERSION}" https://github.com/datadog-labs/bits-cli.git .

RUN case "${TARGETARCH}" in \
        amd64) export GOARCH=amd64 ;; \
        arm64) export GOARCH=arm64 ;; \
        *) echo "Unsupported TARGETARCH=${TARGETARCH}"; exit 1 ;; \
    esac \
    && export GOMAXPROCS=2 \
    && CGO_ENABLED=0 GOOS=linux go build -trimpath -p=2 -o /out/bits .

FROM ${BUILD_FROM}

ENV DEBIAN_FRONTEND=noninteractive \
    HOME=/data \
    PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin

RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        ca-certificates \
        dbus \
        git \
        less \
        nano \
        nginx \
        ttyd \
    && rm -rf /var/lib/apt/lists/*

COPY --from=build /out/bits /usr/local/bin/bits
COPY rootfs /

RUN chmod +x /usr/local/bin/bits \
    /usr/local/bin/bits-launch.sh \
    /usr/local/bin/bits-status.sh \
    /etc/s6-overlay/s6-rc.d/nginx/run \
    /etc/s6-overlay/s6-rc.d/ttyd/run \
    /etc/s6-overlay/s6-rc.d/status/run
