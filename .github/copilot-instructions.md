# Project: Bits AI for Home Assistant

## What this is
A Home Assistant (HA) **add-on** plus a **custom integration** that bring Datadog's
Bits CLI (`bits`) into the HA UI on a single box (HA Green, aarch64, 4 GB RAM, eMMC, HAOS).

Purpose:
- Talk to Bits (Datadog's AI agent) from inside HA, with my Datadog data available.
- Do on-host analysis: Bits can read HA config and, when I turn it on, use the `ha` CLI to
  read logs and host info.
- This is interactive, a person chatting with Bits. It is NOT a headless or autonomous agent.

## Components
1. **Add-on `bits_ai`** (required)
   - Builds Bits CLI **from source** at a pinned git tag (multi-stage Dockerfile).
   - Runs `bits` inside a web terminal (ttyd) behind **HA Ingress** and shows it as a
     sidebar panel called "Bits".
   - nginx sits in front of ttyd and only allows the Ingress proxy (172.30.32.2).
   - Keeps all state under `/data` (HOME=/data) so sign-in, history and settings survive
     restarts and are included in HA backups.
   - Mounts the HA config folder at `/homeassistant`, read-only by default.
   - Optional host tools: the `ha` CLI through the Supervisor API (opt-in, off by default).
   - Optional small status endpoint (JSON) on the internal hassio network for the integration.
   - Creates `/homeassistant/AGENTS.md` from a template if it doesn't exist.
     Bits CLI loads AGENTS.md from the project root automatically.
2. **Custom integration `bits_ai`** (later phase)
   - Discovered through the Supervisor (add-on discovery to `async_step_hassio`).
   - Phase A: status entities only (running, version, signed-in if detectable, open-panel button).
   - Phase B: a native chat window. BLOCKED until Bits CLI is shown to have a documented
     non-interactive or machine-readable mode. Never screen-scrape the terminal app.

## Known facts about Bits CLI (from Datadog docs; do not extend them)
- Supported: macOS, Linux x86_64/arm64, Windows x86_64.
- Install options: Homebrew, or standalone binaries/source from github.com/datadog-labs/bits-cli.
- Sign-in: the user picks a Datadog site and signs in through a browser (OAuth). Credentials
  are stored in the operating system's credential store.
- Interactive terminal app. Asks for approval before reading a file, editing a file, or running a
  shell command. "Full access" turns off the prompts for the current session.
- File tools are limited to the project directory; shell commands are not.
- Loads `AGENTS.md` or `CLAUDE.md` from the project root at session start.
- Session commands: /new, /resume, /fork (/branch), /rename, /web, exit/quit/Ctrl+D.
- Flag: `bits --conversation <ID>` resumes a conversation. `bits --help` lists the rest.
- Usage consumes Datadog AI Credits.

## UNVERIFIED (must be tested, never assumed)
- Source language, toolchain, and build command (read the repo README).
- Whether it builds on aarch64 and needs glibc or works with musl.
- How OAuth sign-in returns to the CLI (localhost callback, pasted code/URL, or device code)
  and whether that works inside a container where the browser is on another machine.
- Where credentials are stored when there's no desktop keyring (file fallback? Secret Service
  over D-Bus? a setting or environment variable for the path?).
- Any flags other than `--conversation` and `--help`: site selection, working directory,
  non-interactive or JSON output.
- Terminal requirements (TERM, colors, mouse) when running under ttyd.

When code depends on something UNVERIFIED, add a comment `# UNVERIFIED: <what> — test: <how>`
and list it in the phase report.

## Rules

### Platform and build
1. Follow current HA add-on conventions: config.yaml, build.yaml, HA Debian base images,
   s6-overlay v3 services, bashio for reading options.
2. Use Debian (glibc), not Alpine, unless the source build is shown to produce a static or
   musl binary.
3. aarch64 is required and amd64 is optional. No other architectures.
4. Build Bits CLI from source at a pinned tag (`BITS_VERSION` build arg) with a multi-stage
   Dockerfile. Only the final binary goes into the runtime image, with no compilers.
5. Keep the on-device build light: limit parallel jobs, clean caches, and document the
   expected build time and memory use in DOCS.md.
6. HOME=/data. Everything stateful lives under /data.

### Security
7. Least privilege by default: config mounted read-only, hassio_api false,
   homeassistant_api false, no host_network, no docker_api, no full_access, no privileged,
   no host ports. Ingress only.
8. Every elevated permission is an explicit add-on option that's off by default, documented in
   DOCS.md with its security impact (security rating change, what Bits could do with it).
9. nginx allows only 172.30.32.2 (the Ingress proxy) and denies everything else.
10. Never log, print, echo, or write Datadog tokens, OAuth codes, or SUPERVISOR_TOKEN.
11. Never extract, copy, or move credentials out of Bits CLI's own storage. The integration never
    holds Datadog credentials.
12. Never turn on Bits "full access" automatically. Approval prompts stay on.
13. Ship an AppArmor profile (apparmor.txt) and keep it as tight as practical.

### Bits CLI usage
14. Treat Bits CLI as interactive. No daemons, schedulers, auto-responders, or wrappers that
    send it keystrokes.
15. Start `bits` in the configured working directory (default /homeassistant). If the user exits
    `bits`, drop to a shell with a short help message instead of killing the panel.
16. Use only documented CLI behavior. Everything else follows the UNVERIFIED rule.

### Add-on options (schema)
- `working_dir` (str, default `/homeassistant`)
- `config_access` (list: `none|ro|rw`, default `ro`)
- `host_tools` (bool, default false): installs or enables the `ha` CLI and uses SUPERVISOR_TOKEN
- `ha_api` (bool, default false): lets Bits read entity states via the Supervisor core proxy
- `seed_agents_md` (bool, default true)
- `log_level` (list: trace|debug|info|notice|warning|error|fatal, default info)
- No Datadog API keys or tokens in options. Sign-in happens interactively in the panel.
  The user may type an API key and application key into the panel; they are stored only
  under /data (mode 0600) for Bits' `--auth api-key` mode, because browser sign-in
  redirects to 127.0.0.1 and cannot reach the device.

## Repo layout (monorepo)
```
/
├── repository.yaml
├── hacs.json
├── README.md
├── .github/
│   ├── copilot-instructions.md
│   └── workflows/
├── bits_ai/
│   ├── config.yaml
│   ├── build.yaml
│   ├── Dockerfile
│   ├── apparmor.txt
│   ├── DOCS.md
│   ├── README.md
│   ├── CHANGELOG.md
│   ├── icon.png / logo.png
│   ├── translations/en.yaml
│   └── rootfs/
│       ├── etc/nginx/...
│       ├── etc/s6-overlay/s6-rc.d/{nginx,ttyd,status}/...
│       └── usr/share/bits_ai/AGENTS.md.template
└── custom_components/bits_ai/
```

### Code style
- Shell: bash, `set -euo pipefail`, bashio logging, shellcheck-clean.
- Python integration (later phase): async only, type hints, coordinator/config flow/strings.
- Keep commits small; update CHANGELOG.md and DOCS.md each phase.

### Process
- Work in phases.
- At each phase end, provide files changed, install/test steps, UNVERIFIED list, and open risks.
- When uncertain, propose a test and do not guess.
