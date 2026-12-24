# Manual testing checklist (HA Green)

## Measured locally (Docker on Apple Silicon, arm64, not a Home Assistant)

Bits CLI v0.0.18, checked with `./tests/run.sh`:

- Builds from source; `bits --version` prints `bits version v0.0.18`.
- Starts on a read-only config folder and shows "Choose your Datadog site".
- Keeps state in `/data/.bits-cli/` (folder `0700`, lock file `0600`).
- `bits --help` lists commands `acp`, `auth`, `help`, `login`, `logout`, `run`,
  `update` and flags `--auth`, `--conversation`, `--disable-local-access`,
  `--org`, `--permissions`, `--site`, `--skill`, `--turbo`, `--version`.

Read in the v0.0.18 source, not yet tried:

- Sign-in accepts the pasted `127.0.0.1` callback address.
- Without a Secret Service keyring, the session goes to a `0600` file.

## Measured on HA Green (add-on 0.2.1)

- The image builds, the AppArmor profile loads and the add-on starts. No AppArmor
  denials were logged during a signed-out session.
- Bits' own browser sign-in cannot return to the device (it redirects to
  `127.0.0.1`). Since 1.1.0 the add-on uses API and application keys instead.

## Environment
- Device:
- HA version:
- Add-on version: 1.1.0
- Build start/end timestamps:

## Results template

1. Add-on builds and starts
   - Build time:
   - Peak memory (if visible):
   - Result: PASS/FAIL

2. Ingress panel vs direct port access
   - Bits panel opens in HA sidebar: PASS/FAIL
   - Direct LAN access to port 8099 blocked: PASS/FAIL

3. `bits --help` output
   - Command run timestamp:
   - Full output:

```
[paste full `bits --help` output here]
```

4. Sign-in flow behavior
   - Site selected:
   - Flow type observed (localhost callback / pasted code or URL / device code):
   - Completed successfully: PASS/FAIL
   - Notes:

5. Credential persistence across restart
   - Still signed in after add-on restart: PASS/FAIL
   - Observed state paths under `/data` (no secrets):

6. AGENTS.md load check
   - First add your home tag to `/homeassistant/AGENTS.md` on the device.
   - Prompt used: `what home tag do I use?`
   - Response includes your home tag: PASS/FAIL

7. Approval prompts
   - File read prompt seen: PASS/FAIL
   - File edit prompt seen: PASS/FAIL
   - Command prompt seen: PASS/FAIL

8. `/web` and `bits --conversation <ID>`
   - `/web` behavior:
   - `bits --conversation <ID>` behavior:

9. Terminal rendering
   - Colors:
   - Resize:
   - Copy/paste:
   - Mobile HA app behavior:

## UNVERIFIED findings from this phase
- # UNVERIFIED: AppArmor enforcement and startup under the profile — test: start the add-on, then in each `config_access` mode try `cat /homeassistant/secrets.yaml` and `touch /homeassistant/x`; check the host log for `apparmor="DENIED"`.
- # UNVERIFIED: web terminal behind real Ingress — test: open the panel, confirm typing, resize and reconnect.
- # UNVERIFIED: API-key sign-in on the device — test: enter the keys in the panel and ask Bits a question.
- # UNVERIFIED: saved keys persist — test: restart the add-on and confirm the panel does not ask again.
- # UNVERIFIED: which application key scopes Bits needs — test: restrict the key and use chat and Datadog tools.
- # UNVERIFIED: ownership of real config files — test: with `config_access=ro`, confirm `touch /homeassistant/x` fails and Bits can read `configuration.yaml`.
- # UNVERIFIED: files created in `rw` mode are owned by uid 65532 until the next add-on start — test: create one and confirm Home Assistant can read and edit it.
- # UNVERIFIED: build time and memory on HA Green — test: record the install duration and host memory while building.
