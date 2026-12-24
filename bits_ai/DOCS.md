# Bits AI add-on

## Install

### Option A: local add-on folder on HAOS
1. Copy `bits_ai/` into `/addons/local/bits_ai/` on your Home Assistant host.
2. Restart Home Assistant Supervisor (or reboot HAOS).
3. Go to **Settings → Add-ons → Add-on Store → Local add-ons**.
4. Open **Bits AI**, click **Install**, then **Start**.

### Option B: add-on repository
1. In Home Assistant, open **Settings → Add-ons → Add-on Store**.
2. Add repository URL: `https://github.com/a-1vtlander/ddog_bits_ai_addon_and_integration`.
3. Install and start **Bits AI**.

## First sign-in walkthrough
1. Open the **Bits** sidebar panel.
2. In the terminal, run `bits` (or wait for the launcher to run it).
3. On first run, choose your Datadog site and complete browser OAuth.
4. Return to the panel after the browser flow finishes.

## Options
- `working_dir` (default `/homeassistant`): directory where `bits` starts.
- `config_access` (`none|ro|rw`, default `ro`):
  - `ro`: default mode; `AGENTS.md` seed runs first, then the add-on remounts `/homeassistant` read-only.
  - `rw`: best-effort remount of `/homeassistant` read-write.
  - `none`: best-effort remount to read-only and fallback to `/data` when `working_dir` is `/homeassistant`.
- `host_tools` (default `false`): keeps Supervisor token available to terminal processes for host tooling.
- `ha_api` (default `false`): allows direct Supervisor core proxy access by preserving Supervisor token.
- `seed_agents_md` (default `true`): writes `/homeassistant/AGENTS.md` from template if missing.
- `log_level` (default `info`): add-on runtime log verbosity.

## Security impact
- Default mode uses Ingress-only access, read-only `/homeassistant`, and no host/network/docker privileges.
- Enabling `host_tools` or `ha_api` increases blast radius if a command is approved in Bits.
- `config_access=rw` can allow write operations to HA configuration (if remount succeeds).

## Build footprint expectations (HA Green, aarch64)
- Phase 0 expectation for first local build: ~8-20 minutes depending on network/cache.
- Expected peak memory during Go compilation: typically under 1.5 GB with `-p=2` and `GOMAXPROCS=2`.

## Step 1 feasibility findings (Bits CLI)
- Language/toolchain and build:
  - `go.mod` declares `go 1.27.5`.
  - `CONTRIBUTING.md` states `Go 1.27.5 or later`.
  - `scripts/build.sh` builds `bin/bits` with `CGO_ENABLED=0 GOOS=<...> GOARCH=<...> go build ... -o .../bin/bits`.
- Interactive behavior and flags:
  - README documents `bits --conversation YOUR_CONVERSATION_ID`.
  - README documents `/resume`, `/fork`, `/rename`, `/web`, and `bits --help`.
  - README also documents non-interactive mode via `bits run --prompt ... --delivery adeep` (JSONL output), so terminal scraping is not required for later machine-readable workflows.
- Sign-in behavior:
  - README: \"On first launch, choose your Datadog site and sign in through your browser.\"
- Credential persistence behavior:
  - README says browser sign-in needs no API keys.
  - `internal/auth/store.go` says sessions are stored in native OS credential manager and on Linux fallback to a mode-0600 JSON file when no Secret Service keyring is available.
  - `internal/auth/keyring_probe_linux.go` confirms Linux keyring detection uses D-Bus Secret Service (`org.freedesktop.secrets`).
- Runtime dependencies:
  - CA certificates required for Datadog HTTPS endpoints.
  - D-Bus/Secret Service is only needed for native keyring mode; file fallback is implemented for Linux without keyring.
  - `git` is not documented as required to launch Bits itself, but is included in this add-on to support user-approved shell workflows in project directories.
- Recommendation:
  - Use both local on-device build (Supervisor build) and CI image build. Local build validates HA Green feasibility; CI improves repeatability and avoids repeated compile cost on eMMC devices.

## UNVERIFIED
- # UNVERIFIED: `/homeassistant` remount behavior inside HA add-on container — test: set `config_access=rw` and verify `touch /homeassistant/.bits_ai_rw_test` from panel.
- # UNVERIFIED: Linux keyring availability with Secret Service in HAOS container — test: run first login, restart add-on, confirm whether state is loaded from OS keyring or fallback file under `/data`.
- # UNVERIFIED: OAuth callback completion mechanics inside Ingress terminal — test: perform full login flow from external browser and confirm CLI returns to prompt without manual token copy.
- # UNVERIFIED: terminal graphics/mouse behavior for Bits advanced UI under ttyd — test: validate color, resize, copy/paste, and `/web` on desktop and mobile HA clients.

## Troubleshooting
- If panel does not load, check add-on logs for nginx/ttyd startup errors.
- If `bits` fails to authenticate, run `bits login` manually in panel and follow prompts.
- If sign-in does not persist, inspect `/data/.bits-cli/` and `/data` file ownership (do not print secrets).

## AI Credits
Bits usage consumes Datadog AI Credits.
