# Phase 0/1 manual testing checklist (HA Green)

## Environment
- Device:
- HA version:
- Add-on version: 0.1.0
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
   - Prompt used: `what home tag do I use?`
   - Response includes `home:baselander`: PASS/FAIL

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
- # UNVERIFIED: OAuth callback mechanics inside this HA Ingress setup — test: complete sign-in and record exact callback/input path.
- # UNVERIFIED: keyring vs file credential storage backend on HAOS — test: inspect `/data` after login and restart.
- # UNVERIFIED: rw remount support for `/homeassistant` in this container — test: set `config_access=rw`, attempt write, then revert.
