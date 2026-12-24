# Bits AI

Chat with Datadog's Bits CLI from the Home Assistant sidebar. Home Assistant now
calls add-ons "apps"; this guide uses "add-on" for the same thing.

**Status: experimental.** It passes local container tests but has not yet run on
Home Assistant. See [TESTING.md](TESTING.md).

## Install

### Local add-on folder on HAOS

1. Copy `bits_ai/` to `/addons/bits_ai/` on the Home Assistant host (the `addons`
   share of the Samba add-on).
2. In **Settings → Apps → App store**, open the menu and choose **Check for updates**.
3. Under **Local apps**, install **Bits AI** and start it.

### Add-on repository

1. In the app store menu, choose **Repositories** and add
   `https://github.com/a-1vtlander/ddog_bits_ai_addon_and_integration`.
2. Install and start **Bits AI**.

The device builds the image itself, including Bits CLI from source.

## Sign in

Bits signs in with a Datadog **API key** and **application key**. There is no
browser step: Datadog's browser sign-in returns to `127.0.0.1`, which cannot
reach the Home Assistant device.

1. In Datadog, create an API key (Organization Settings → API Keys) and an
   application key (Personal Settings → Application Keys). Use a new pair, so
   you can revoke it without affecting anything else.
2. Open the sidebar panel (administrators only).
3. Enter your Datadog site, then paste each key. The keys stay hidden as you type.
   Bits starts.

To change the keys, run `bits-keys`. To delete them, run `bits-keys remove` and
revoke them in Datadog.

The keys are stored in `/data/.bits-ai/api-keys`:

- Only the Bits user and `root` can read the file. It is **not encrypted** and is
  **included in Home Assistant backups**.
- Commands Bits runs do not inherit the keys, but a command you approve can still
  read the file, because it runs as the same user. Read commands before approving.
- An application key has all your permissions unless you give it scopes. Which
  scopes Bits needs is not yet known.

## Using the terminal

- Bits starts automatically. When you exit it, you get a shell; type `bits` to return.
- Each browser tab is a separate session. Closing the tab ends it.
- Resume a conversation with `bits --conversation <ID>` or `/resume`.
- Bits asks before it reads or edits a file or runs a command. The add-on never
  turns this off.

## Options

| Option | Default | What it does |
| --- | --- | --- |
| `working_dir` | `/homeassistant` | Folder Bits starts in; its file tools are limited to it. A missing folder, `/` or `/data` is replaced by `/data/workspace`. |
| `config_access` | `ro` | `none`, `ro` or `rw` access to your configuration. See below. |
| `host_tools` | `false` | Puts the `ha` CLI and the Supervisor token in the terminal. Limited, see below. |
| `ha_api` | `false` | Puts the Supervisor token in the terminal. Limited, see below. |
| `seed_agents_md` | `true` | Creates `/homeassistant/AGENTS.md` if missing. Skipped when `config_access` is `none`. |
| `log_level` | `info` | Verbosity of the add-on's own log messages. |

Restart the add-on after changing options.

### Config access

| Value | Your configuration | How it is enforced |
| --- | --- | --- |
| `none` | No access | Bits starts with `--disable-local-access`, which also stops it reading **any** local file or running commands. AppArmor blocks the folder. |
| `ro` | Read | The terminal runs as an unprivileged user that cannot change your files. AppArmor also blocks writes. |
| `rw` | Read and change | The terminal user gets the `DAC_OVERRIDE` capability, within the limits of AppArmor. |

The configuration folder is mounted writable so that `rw` can work; `ro` and
`none` are enforced inside the add-on. With `ro`, AppArmor also blocks
`secrets.yaml` and `.storage/`, which hold passwords and tokens. `rw` has no
such block. Files Bits created in `rw` are handed to `root` at the next start,
so `ro` protects them again.

AppArmor **enforcement has not been checked on a device yet**. Without AppArmor:

- `secrets.yaml` can be read in `ro`.
- `none` still stops Bits itself, but a command you type in the shell can read the folder.

### Sending data to Datadog

Whatever Bits reads is sent to Datadog as part of the conversation. Check before
you approve a read.

### Host tools and Home Assistant API

These two options **do very little in this version**. The add-on does not request
Supervisor API access (`hassio_api`) or Core API access (`homeassistant_api`), so
Home Assistant refuses most `ha` commands, including reading logs, and all Core
API calls. Granting that access is a separate decision:

- Reading logs needs the `manager` role, which can also control apps, the host and
  the OS, and lowers the security rating by 1.
- Core API access acts as a Home Assistant administrator.

When both options are off, the Supervisor token is removed before the terminal starts.

## Security

- Access is through Ingress only. nginx accepts only the Ingress proxy, and no
  host ports are opened.
- No host network, Docker socket, full access or added privileges.
- The terminal runs as an unprivileged user with `no-new-privileges`.
- A status file (add-on state and versions, nothing sensitive) is served on port
  8098 of the internal add-on network for the future integration.

## Building

Versions and checksums are pinned at the top of the [Dockerfile](Dockerfile). To
change `BITS_VERSION`, update `BITS_COMMIT` too.

The build is limited to two parallel jobs. On an Apple Silicon Mac, compiling Bits
took 17 seconds and peaked near 1 GB of memory, and the image is about 380 MB.
Time and memory on the HA Green are **not yet measured**; expect it to be much slower.

## Tests

From the repository root, with Docker running:

```sh
./tests/run.sh
```

This checks the shell scripts, compiles the AppArmor profile, builds the image and
runs it next to a fake Supervisor. It needs no Home Assistant or Datadog account.
It does not test AppArmor enforcement, real Ingress or signing in.

## Troubleshooting

Run these in the Terminal & SSH add-on.

| Problem | Command |
| --- | --- |
| Install or build failed | `ha supervisor logs -n 2000` |
| Installed but will not start | The add-on's **Log** tab |
| AppArmor blocking something | `ha host logs -n 1000 \| grep -i apparmor` |

Build messages from this add-on start with `=== bits_ai`. Supervisor prints the
build output only when a build fails. For more detail from Supervisor itself, run
`ha supervisor options --logging debug`, then `ha supervisor reload`, and set it
back to `info` afterwards.

## AI Credits

Using Bits consumes Datadog AI Credits.
