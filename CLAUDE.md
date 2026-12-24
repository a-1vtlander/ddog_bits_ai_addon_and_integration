# CLAUDE.md — Bits AI for Home Assistant (development repo)

## Mission
Maintain and extend a Home Assistant add-on and a custom integration that bring Datadog's
Bits CLI into HA on an HA Green (aarch64, 4 GB RAM, eMMC, HAOS). Users chat with Bits
interactively from HA and do on-host analysis with their Datadog data available.

The first scaffold was generated with GitHub Copilot following .github/copilot-instructions.md.
That file is still the source of truth for layout, options and rules. This file adds the
review, hardening and later-phase guidance.

## Architecture
```
HA Frontend ──Ingress (HA auth)──► nginx :8099 (allow 172.30.32.2 only)
                                        └─► ttyd 127.0.0.1:7681 ─► bash ─► bits
                                   /data           (HOME, Bits state, persisted, backed up)
                                   /homeassistant  (HA config, ro by default)
                                   ha CLI          (opt-in, via SUPERVISOR_TOKEN)
                                   status :8098    (internal JSON, for the integration)

custom_components/bits_ai
  ├─ discovery via Supervisor (add-on → async_step_hassio)
  ├─ Phase A: status entities (running, version, signed_in?, open-panel button)
  └─ Phase B: chat window (custom panel), BLOCKED on a documented non-interactive Bits mode

Bits CLI ──HTTPS──► Datadog (OAuth sign-in, Bits Chat; conversations visible in Datadog)
```

## Facts vs. unknowns
Documented facts about Bits CLI are listed in .github/copilot-instructions.md. Don't add
behavior on top of them. Before any work, read bits_ai/TESTING.md results. They are the
measured truth for this device (help output, sign-in flow, credential location).
If TESTING.md results are empty, the first job is to help me fill them in, not to write more code.

## Decision rules for the unknowns
- Sign-in (decided): use Bits' `--auth api-key` mode. The user types the keys into the
  panel once; they live under /data with 0600, never in options, HA storage or the
  integration. Switch back to browser or code sign-in if Bits gains one that works
  from another machine.
- Sign-in callback:
  - If the CLI accepts a pasted code or redirect URL, or supports device code: document it,
    done.
  - If it only accepts a localhost callback: don't proxy OAuth through Ingress (the redirect
    URI is owned by Datadog). Don't copy credentials from another machine. Write up the
    limitation and a draft GitHub issue for datadog-labs/bits-cli asking for headless or
    container sign-in, then stop for my decision.
- Credential storage:
  - If the CLI uses a file under HOME: confirm it's under /data with 0600 permissions. Done.
  - If it needs Secret Service (D-Bus keyring): evaluate running a session D-Bus and
    a headless keyring stored under /data. Write up the security tradeoffs and get my
    approval before implementing.
  - Never move Bits credentials into HA's .storage or the integration.
- Chat window (Phase B): only proceed if `bits --help` or the repo docs show a supported
  non-interactive, JSON, stdio or server mode. Otherwise write the issue draft and stop.

## Rules (in addition to copilot-instructions.md)
1. Verify HA specifics against current developer docs before relying on them: base image
   names, s6 layout, Ingress headers, discovery, the Supervisor add-on info helpers available
   to integrations, and hassfest/HACS requirements. Cite the doc section in the PR description.
2. Least privilege. Any change that raises privileges must state the security rating impact
   and default to off.
3. No secrets in logs, diagnostics, issue drafts or tests. Integration diagnostics must
   redact everything.
4. Bits stays interactive with approvals on. No automation that sends keystrokes to the
   terminal app.
5. On-device build: keep peak memory under about 2.5 GB, document build time, and offer a
   CI-built image as the recommended path.
6. Every phase ends with a report: changes, test steps on the HA Green, an UNVERIFIED list,
   risks, and what you need from me.
7. Prefer small PRs. Update CHANGELOG.md and DOCS.md every time.
8. No personal details anywhere in the repo (names, emails, places, organisation names,
   home tags, dashboard or monitor names). They belong in `AGENTS.md` on the device.
