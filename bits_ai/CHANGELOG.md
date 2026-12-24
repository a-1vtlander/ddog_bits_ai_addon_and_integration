# Changelog

## 1.1.0
### Changed
- Bits signs in with a Datadog API key and application key, asked for once in the
  panel. No browser redirect. Replaces the `bits login` step added in 1.0.0.

### Added
- `bits-keys` to change the saved keys, `bits-keys remove` to delete them.

### Fixed
- A version bump no longer repeats the package install and downloads on rebuild.

## 1.0.0
### Fixed
- Signing in works from the web terminal. When signed out, the terminal runs
  `bits login`, which shows the link as text; Bits' own screen could not copy it.

## 0.2.2
- The image build reports each step, command, memory, disk and compile progress.
- The add-on log shows versions, options and each service starting.

## 0.2.0
### Fixed
- The image now builds: ttyd comes from a pinned upstream release.
- Read-only config access is enforced; 0.1.0 left the folder writable.
- Sign-in is stored under `/data` and survives restarts.
- The AppArmor profile allows the add-on to start.
- Bits reports its real version instead of a development build.

### Changed
- The terminal runs as an unprivileged user, with an AppArmor sub-profile per
  `config_access` value. `ro` also blocks `secrets.yaml` and `.storage/`.
- `config_access: none` starts Bits with `--disable-local-access`.
- The Supervisor token is removed unless `host_tools` or `ha_api` is on.
- Debian `trixie` base image; `build.yaml` replaced by Dockerfile arguments.
- D-Bus removed; Bits uses its file-based credential store.
- Status JSON moved to `/status.json` on port 8098.

### Added
- `ha` CLI for `host_tools`.
- Local test suite: `./tests/run.sh`.

## 0.1.0
- Initial Phase 0/1 add-on scaffold for Bits AI.
- Multi-stage Docker build of Bits CLI from pinned source tag.
- Ingress-only nginx + ttyd terminal runtime with launcher script.
- AGENTS.md template seeding and initial docs/testing checklist.
