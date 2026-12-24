"""Container tests for the bits_ai add-on. Run everything with ./tests/run.sh."""

import json
import pathlib
import subprocess
import sys
import time
import unittest
import uuid

TESTS = pathlib.Path(__file__).resolve().parent
ROOT = TESTS.parent
IMAGE = "bits_ai:test"
HELPER_IMAGE = "python:3-alpine"
NETWORK = "bits_ai_test"
SUBNET = "172.30.32.0/23"  # the hassio network, so nginx sees the real proxy address
INGRESS_IP = "172.30.32.2"
ADDON_IP = "172.30.32.10"
TOKEN = "test-supervisor-token-5f1c9a"


def log(message):
    print(f"    | {message}", file=sys.stderr, flush=True)


def log_block(title, text):
    log(f"--- {title}")
    for line in text.strip().splitlines():
        log(line)
    log("---")


def docker(*args, check=True, timeout=120):
    result = subprocess.run(
        ["docker", *args], capture_output=True, text=True, timeout=timeout
    )
    if check and result.returncode != 0:
        raise AssertionError(f"docker {' '.join(args)}\n{result.stdout}{result.stderr}")
    return result


def manifest_value(key):
    for line in (ROOT / "bits_ai/config.yaml").read_text().splitlines():
        if line.startswith(f"{key}:"):
            return line.split(":", 1)[1].strip().strip('"')
    raise KeyError(key)


def default_options():
    """Option defaults exactly as config.yaml declares them."""
    options, inside = {}, False
    for line in (ROOT / "bits_ai/config.yaml").read_text().splitlines():
        if line == "options:":
            inside = True
        elif inside and line.startswith("  "):
            key, value = (part.strip() for part in line.split(":", 1))
            options[key] = {"true": True, "false": False}.get(value, value)
        elif inside:
            break
    return options


def setUpModule():
    docker("network", "rm", NETWORK, check=False)
    # Automatic addresses come from the upper half, away from the fixed ones.
    docker(
        "network", "create", "--subnet", SUBNET, "--ip-range", "172.30.33.0/24", NETWORK
    )


def tearDownModule():
    docker("network", "rm", NETWORK, check=False)


class Volumes:
    """A fake Home Assistant config folder and an add-on /data folder."""

    def __init__(self):
        suffix = uuid.uuid4().hex[:8]
        self.data = f"bits_ai_data_{suffix}"
        self.config = f"bits_ai_config_{suffix}"
        self.shell(
            "cd /homeassistant"
            " && echo 'homeassistant:' > configuration.yaml"
            " && mkdir -m 0755 .storage"
            " && install -m 0600 /dev/null .storage/auth"
        )

    def shell(self, script):
        """Run a command as root against the volumes, as Home Assistant would."""
        log(f"host-side command on the fake volumes: {script}")
        return docker(
            "run", "--rm", "--entrypoint", "bash",
            "-v", f"{self.data}:/data", "-v", f"{self.config}:/homeassistant",
            IMAGE, "-c", script,
        ).stdout

    def remove(self):
        docker("volume", "rm", "-f", self.data, self.config)


class Addon:
    """The add-on running next to a mock Supervisor on a hassio-like network."""

    def __init__(self, volumes, stub=True, **options):
        self.volumes = volumes
        self.stub = stub
        self.options = {**default_options(), **options}
        suffix = uuid.uuid4().hex[:8]
        self.name = f"bits_ai_addon_{suffix}"
        self.supervisor = f"bits_ai_supervisor_{suffix}"

    def __enter__(self):
        changed = {k: v for k, v in self.options.items() if v != default_options()[k]}
        log(f"starting add-on with {changed or 'default options'}")
        try:
            docker(
                "run", "-d", "--name", self.supervisor, "--network", NETWORK,
                "--network-alias", "supervisor", "-v", f"{TESTS}:/tests:ro",
                "-e", f"OPTIONS={json.dumps(self.options)}",
                HELPER_IMAGE, "python", "/tests/mock_supervisor.py",
            )
            self._wait_for_supervisor()
            stub = (
                ["-v", f"{TESTS}/stub_bits.sh:/usr/local/bin/bits:ro"] if self.stub else []
            )
            docker(
                "run", "-d", "--name", self.name, "--network", NETWORK, "--ip", ADDON_IP,
                "-e", f"SUPERVISOR_TOKEN={TOKEN}", "-e", f"HASSIO_TOKEN={TOKEN}",
                "-v", f"{self.volumes.data}:/data",
                "-v", f"{self.volumes.config}:/homeassistant",
                "-v", f"{TESTS}:/probe:ro", *stub, IMAGE,
            )
            self._wait_until_ready()
        except BaseException:
            self.__exit__()
            raise
        return self

    def __exit__(self, *_):
        log_block("add-on log", self.logs())
        docker("rm", "-f", self.name, self.supervisor, check=False)

    def _wait_for_supervisor(self):
        probe = "import urllib.request; urllib.request.urlopen('http://127.0.0.1/', timeout=2)"
        deadline = time.time() + 30
        while docker("exec", self.supervisor, "python", "-c", probe, check=False).returncode:
            if time.time() > deadline:
                raise AssertionError("mock Supervisor did not start")
            time.sleep(0.2)

    def _wait_until_ready(self):
        deadline = time.time() + 60
        while time.time() < deadline:
            state = docker("inspect", "-f", "{{.State.Running}}", self.name)
            if state.stdout.strip() != "true":
                break
            if self.http_status(INGRESS_IP) == "200":
                log("add-on is ready")
                return
            time.sleep(1)
        raise AssertionError(f"add-on did not become ready:\n{self.logs()}")

    def client(self, ip, code, *args, check=True):
        return docker(
            "run", "--rm", "--network", NETWORK, "--ip", ip, "-v", f"{TESTS}:/tests:ro",
            HELPER_IMAGE, "python", *code, *args, check=check,
        )

    def http_status(self, ip, port=8099, path="/"):
        script = (
            "import sys, urllib.request, urllib.error\n"
            "try: print(urllib.request.urlopen(sys.argv[1], timeout=5).status)\n"
            "except urllib.error.HTTPError as e: print(e.code)\n"
            "except OSError: print('unreachable')\n"
        )
        url = f"http://{ADDON_IP}:{port}{path}"
        status = self.client(ip, ["-c", script], url).stdout.strip()
        log(f"GET {url} from {ip} -> {status}")
        return status

    def logs(self):
        result = docker("logs", self.name)
        return result.stdout + result.stderr

    def terminal(self, *steps, timeout=30):
        spec = {"host": ADDON_IP, "steps": list(steps), "timeout": timeout}
        for _, line in steps:
            if line is not None:
                log(f"typing in the web terminal: {line}")
        result = self.client(
            INGRESS_IP, ["/tests/terminal_client.py"], json.dumps(spec), check=False
        )
        log_block("terminal output", result.stdout)
        if result.returncode != 0:
            raise AssertionError(f"{result.stdout}{result.stderr}\n{self.logs()}")
        return result.stdout

    def shell(self, command):
        """Type one command into the shell that follows Bits."""
        return self.terminal(
            ["Bits exited", f"{command}; echo DO''NE"], ["DONE\n", None]
        )

    def probe(self):
        output = self.shell(f"bash /probe/probe.sh {TOKEN[::-1]}; pwd")
        report = output.split("PROBE_END")[0]
        facts = dict(
            line.split("=", 1) for line in report.splitlines() if "=" in line and " " not in line.split("=")[0]
        )
        facts["cwd"] = output.split("PROBE_END\n")[-1].splitlines()[0]
        return facts


class AddonTestCase(unittest.TestCase):
    options = {}

    @classmethod
    def setUpClass(cls):
        cls.volumes = Volumes()
        cls.addClassCleanup(cls.volumes.remove)
        cls.addon = Addon(cls.volumes, **cls.options).__enter__()
        cls.addClassCleanup(cls.addon.__exit__)


class DefaultOptionsTest(AddonTestCase):
    """config_access=ro, no host tools."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.facts = cls.addon.probe()

    def test_only_the_ingress_proxy_can_reach_the_terminal(self):
        self.assertEqual(self.addon.http_status(INGRESS_IP), "200")
        self.assertEqual(self.addon.http_status("172.30.32.9"), "403")
        self.assertEqual(self.addon.http_status("172.30.32.9", port=7681), "unreachable")

    def test_status_endpoint(self):
        script = "import sys, urllib.request; print(urllib.request.urlopen(sys.argv[1]).read().decode())"
        url = f"http://{ADDON_IP}:8098/status.json"
        status = json.loads(self.addon.client("172.30.32.9", ["-c", script], url).stdout)
        self.assertEqual(status["status"], "running")
        self.assertEqual(status["version"], manifest_value("version"))

    def test_session_is_unprivileged(self):
        self.assertEqual(self.facts["uid"], "65532")
        self.assertEqual(self.facts["no_new_privs"], "1")
        self.assertEqual(int(self.facts["cap_eff"], 16), 0)

    def test_session_starts_in_the_config_folder(self):
        self.assertEqual(self.facts["cwd"], "/homeassistant")

    def test_config_is_readable_but_not_writable(self):
        self.assertEqual(self.facts["read_config"], "yes")
        self.assertEqual(self.facts["edit_config"], "no")
        self.assertEqual(self.facts["new_file"], "no")

    def test_root_only_auth_store_is_not_readable(self):
        self.assertEqual(self.facts["read_auth"], "no")

    def test_supervisor_token_is_out_of_reach(self):
        self.assertEqual(self.facts["token_env"], "")
        self.assertEqual(self.facts["token_files"], "")
        self.assertNotIn(TOKEN, self.addon.logs())

    def test_bits_state_goes_to_data(self):
        self.assertEqual(self.facts["home"], "/data")
        self.assertEqual(self.facts["config_dir"], "/data/.bits-cli")

    def test_host_tools_are_not_on_path(self):
        self.assertEqual(self.facts["ha"], "")

    def test_agents_md_is_seeded(self):
        self.assertIn("Home context", self.volumes.shell("cat /homeassistant/AGENTS.md"))


class ReadWriteTest(AddonTestCase):
    options = {"config_access": "rw"}

    def test_config_is_writable_and_token_still_hidden(self):
        facts = self.addon.probe()
        self.assertEqual(facts["uid"], "65532")
        self.assertEqual(facts["edit_config"], "yes")
        self.assertEqual(facts["new_file"], "yes")
        self.assertEqual(facts["token_env"], "")
        self.assertEqual(facts["token_files"], "")


class NoAccessTest(AddonTestCase):
    options = {"config_access": "none"}

    def test_bits_runs_without_local_access(self):
        output = self.addon.shell("bits; bits login")
        self.assertEqual(output.count("STUB-BITS args=[--disable-local-access]"), 2)
        self.assertIn("STUB-BITS args=[login]", output)

    def test_session_stays_out_of_the_config_folder(self):
        self.assertEqual(self.addon.probe()["cwd"], "/data/workspace")
        self.assertEqual(
            self.volumes.shell("ls /homeassistant/AGENTS.md 2>/dev/null || true"), ""
        )


class HostToolsTest(AddonTestCase):
    options = {"host_tools": True}

    def test_ha_cli_and_token_are_available(self):
        output = self.addon.shell('ha --help | head -1; echo "len=${#SUPERVISOR_TOKEN}"')
        self.assertIn(f"len={len(TOKEN)}", output)
        self.assertNotIn("command not found", output)
        self.assertIn("hassio_api off", self.addon.logs())
        self.assertNotIn(TOKEN, self.addon.logs())


class HaApiTest(AddonTestCase):
    options = {"ha_api": True}

    def test_token_without_ha_cli(self):
        facts = self.addon.probe()
        self.assertEqual(facts["token_env"], "SUPERVISOR")
        self.assertEqual(facts["ha"], "")


class WorkingDirTest(AddonTestCase):
    options = {"working_dir": "/data"}

    def test_working_dir_cannot_cover_bits_credentials(self):
        self.assertEqual(self.addon.probe()["cwd"], "/data/workspace")


class PersistenceTest(unittest.TestCase):
    def setUp(self):
        self.volumes = Volumes()
        self.addCleanup(self.volumes.remove)

    def test_state_and_edited_agents_md_survive_a_new_container(self):
        with Addon(self.volumes) as addon:
            addon.shell('echo kept > "$HOME/marker"')
        self.volumes.shell("echo mine > /homeassistant/AGENTS.md")
        with Addon(self.volumes) as addon:
            self.assertIn("kept", addon.shell('cat "$HOME/marker"'))
        self.assertEqual(self.volumes.shell("cat /homeassistant/AGENTS.md"), "mine\n")

    def test_files_made_in_rw_mode_are_read_only_again_in_ro(self):
        with Addon(self.volumes, config_access="rw") as addon:
            addon.shell("echo original > /homeassistant/made_in_rw.yaml")
        with Addon(self.volumes) as addon:
            addon.shell("echo changed >> /homeassistant/made_in_rw.yaml")
        self.assertEqual(
            self.volumes.shell("cat /homeassistant/made_in_rw.yaml"), "original\n"
        )

    def test_seeding_can_be_turned_off(self):
        with Addon(self.volumes, seed_agents_md=False):
            pass
        self.assertEqual(
            self.volumes.shell("ls /homeassistant/AGENTS.md 2>/dev/null || true"), ""
        )

    def test_invalid_access_mode_stops_the_add_on(self):
        with self.assertRaisesRegex(AssertionError, "did not become ready"):
            with Addon(self.volumes, config_access="everything"):
                pass


class ApiKeyTest(AddonTestCase):
    def test_keys_are_asked_once_stored_privately_and_removable(self):
        api_key, app_key = "fake-api-key-1a2b", "fake-app-key-3c4d"
        self.volumes.shell("touch /data/stub_signed_out")
        first = self.addon.terminal(
            ["Datadog site [", "https://app.us5.datadoghq.com/account"],
            ["API key (hidden): ", api_key],
            ["Application key (hidden): ", app_key],
            ["Bits exited", "env | grep -c '^DD_'; echo DO''NE"],
            ["DONE\n", None],
        )
        self.assertIn("args=[--auth api-key --site api.us5.datadoghq.com]", first)
        self.assertIn("hidden from commands: DD_API_KEY,DD_APP_KEY", first)
        self.assertNotIn(api_key, first)
        self.assertNotIn(app_key, first)
        self.assertIn("\n0\n", first)  # the shell itself never holds the keys
        self.assertEqual(
            self.volumes.shell("stat -c '%U %a' /data/.bits-ai/api-keys"), "bits 600\n"
        )
        self.assertNotIn(api_key, self.addon.logs())

        second = self.addon.shell(
            'bits-keys remove; test -e "$HOME/.bits-ai/api-keys" || echo GO\'\'NE'
        )
        self.assertNotIn("Datadog site [", second)
        self.assertIn("args=[--auth api-key", second)
        self.assertIn("GONE\n", second)


class RealBitsTest(unittest.TestCase):
    """The real binary, not the stub. Nothing signs in to Datadog."""

    def setUp(self):
        self.volumes = Volumes()
        self.addCleanup(self.volumes.remove)

    def test_starts_with_saved_keys_without_browser_sign_in(self):
        self.volumes.shell(
            "mkdir /data/.bits-ai && printf '%s\\n' api.datadoghq.com x y > /data/.bits-ai/api-keys"
        )
        with Addon(self.volumes, stub=False) as addon:
            output = addon.terminal(["API key auth", None])
        self.assertNotIn("Choose your Datadog site", output)

    def test_full_screen_accepts_the_no_local_access_flag_and_keeps_state_in_data(self):
        with Addon(self.volumes, stub=False, config_access="none") as addon:
            addon.terminal(
                ["Datadog site [", "\x03"],
                ["Bits exited", "bits"],
                ["Choose your Datadog site", None],
            )
        state = self.volumes.shell("stat -c '%U %a' /data/.bits-cli /data/.bits-cli/*")
        self.assertTrue(state.startswith("bits 700\n"), state)
        self.assertNotIn("root", state)

    def test_reports_the_pinned_version(self):
        dockerfile = (ROOT / "bits_ai/Dockerfile").read_text()
        pinned = dockerfile.split("ARG BITS_VERSION=", 1)[1].split()[0]
        output = docker("run", "--rm", "--entrypoint", "bits", IMAGE, "--version").stdout
        self.assertEqual(output.split()[-1], pinned)


if __name__ == "__main__":
    unittest.main()
