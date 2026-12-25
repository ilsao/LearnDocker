"""APP-1..6, ARCH-3/4, COURSE-3..6, CHECK-2. Local Docker only."""

import json
import os
import secrets
import socket
import subprocess
import tempfile
import time
import unittest
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import ProxyHandler, Request, build_opener

from playwright.sync_api import sync_playwright

from tests.test_workspace import export


def free_port():
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return str(sock.getsockname()[1])


class DockerLab(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Use the same CLI environment for the guard and for every fixture.
        cls.docker_env = {
            k: os.environ[k] for k in ("HOME", "PATH", "DOCKER_CONFIG") if k in os.environ
        }
        endpoint = subprocess.check_output(
            ["docker", "context", "inspect", "--format", "{{.Endpoints.docker.Host}}"],
            env=cls.docker_env,
            text=True,
            timeout=15,
        ).strip()
        if not endpoint.startswith("unix://"):
            raise RuntimeError("Choose a local Docker socket before running the lab fixtures")
        version = subprocess.check_output(
            ["docker", "info", "--format", "{{.OSType}} {{.ServerVersion}}"],
            env=cls.docker_env,
            text=True,
            timeout=15,
        ).split()
        if version[0] != "linux" or int(version[1].split(".")[0]) < 28:
            raise RuntimeError(
                "Reference network tests require Docker Engine 28+ with Linux containers"
            )

    def setUp(self):
        self.name = "ldtest-" + secrets.token_hex(5)
        self.port = free_port()
        self.url = "http://127.0.0.1:" + self.port
        self.env = self.docker_env.copy()
        self.env.update(COMPOSE_PROJECT_NAME=self.name, LAB_PORT=self.port)
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name) / "lab"
        self.client = build_opener(ProxyHandler({}))
        self.password = secrets.token_hex(24)

    def run_cmd(self, *args, check=True, timeout=180):
        result = subprocess.run(
            args, cwd=self.root, env=self.env, text=True, capture_output=True, timeout=timeout
        )
        if check and result.returncode:
            self.fail(
                f"{args} [{result.returncode}]\n"
                + (result.stderr + result.stdout)[-1800:].replace(self.password, "***")
            )
        return result.stdout.strip() if check else result

    def compose(self, *args, **options):
        return self.run_cmd("docker", "compose", *args, **options)

    def remove_superseded_images(self):
        # Rebuilding in deploy mode moves the Compose tag, so down --rmi
        # local only sees the last build. Never prune a shared daemon.
        query = (
            "docker",
            "image",
            "ls",
            "-q",
            "--no-trunc",
            "--filter",
            "dangling=true",
            "--filter",
            f"label=com.docker.compose.project={self.name}",
        )
        for image in set(self.run_cmd(*query).splitlines()):
            self.run_cmd("docker", "image", "rm", image)
        self.assertEqual(self.run_cmd(*query), "")

    def stack(self, lab):
        export(lab, self.root, "--solution")
        if lab == 2:
            (self.root / ".env").write_text(f"DB_PASSWORD={self.password}\n")
        else:
            (self.root / "secrets").mkdir()
            (self.root / "secrets/db_password").write_text(self.password + "\n")
        self.compose("config", "-q")
        self.addCleanup(self.remove_superseded_images)
        self.addCleanup(self.compose, "down", "-v", "--rmi", "local", "--remove-orphans")
        self.compose("up", "-d", "--build", "--wait", "--wait-timeout", "90", timeout=360)
        self.run_cmd("sh", "tests/smoke-test.sh", self.url)
        for service in self.compose("config", "--services").splitlines():
            info = self.info(service)
            self.assertTrue(info["State"]["Running"])
            self.assertGreater(info["HostConfig"]["Memory"], 0)
            self.assertGreater(info["HostConfig"]["NanoCpus"], 0)

    def info(self, service):
        return json.loads(self.run_cmd("docker", "inspect", self.compose("ps", "-q", service)))[0]

    def request(self, path, status=200, content=None, wait=0, raw=False, method="GET"):
        data = json.dumps({"content": content}).encode() if content is not None else None
        req = Request(
            self.url + path,
            data,
            {"Content-Type": "application/json"},
            method="PUT" if data is not None else method,
        )
        deadline = time.monotonic() + wait
        while True:
            try:
                with self.client.open(req, timeout=6) as response:
                    code, body = response.status, response.read()
            except HTTPError as error:
                with error:
                    code, body = error.code, error.read()
            except OSError:
                code, body = 0, b""
            if code == status or time.monotonic() >= deadline:
                break
            time.sleep(0.25)
        self.assertEqual(code, status, path)
        self.assertNotIn(self.password.encode(), body)
        if not raw and code == 200 and path != "/":
            return json.loads(body)
        return body

    def start_fixture(self, suffix, *args):
        """Register the exact ID before Docker tries to bind a port."""
        cid = self.run_cmd("docker", "create", "--name", self.name + "-" + suffix, *args)
        self.addCleanup(self.run_cmd, "docker", "rm", "-f", cid, check=False)
        try:
            self.run_cmd("docker", "start", cid)
        except (AssertionError, subprocess.TimeoutExpired):
            self.run_cmd("docker", "rm", "-f", cid)
            raise
        return cid

    def test_lab1_identity_and_config(self):
        export(1, self.root, "--solution")
        self.run_cmd("docker", "build", "-t", self.name, ".", timeout=360)
        self.addCleanup(self.run_cmd, "docker", "image", "rm", self.name)
        for index, message in enumerate(("Hello Docker", "Hello A", "Hello B")):
            args = ["-e", "APP_MESSAGE=" + message] if index else []
            name = self.start_fixture(
                str(index),
                "--memory=128m",
                "--cpus=0.5",
                "-p",
                f"127.0.0.1:{self.port}:8000",
                *args,
                self.name,
            )
            self.request("/live", wait=15)
            data = json.loads(self.request("/"))
            self.assertEqual(data["message"], message)
            self.assertEqual(data["pid"], 1)
            if not index:
                self.run_cmd("sh", "tests/smoke-test.sh", self.url)
            self.run_cmd("docker", "stop", name)

    def test_lab2_schema_outage_and_replacement(self):
        self.stack(2)
        self.request("/notes/unknown", 404)
        for value in ("", "引號' / 雪\n第二行", "final"):
            expected = {"key": "test", "content": value}
            self.assertEqual(self.request("/notes/test", content=value), expected)
            self.assertEqual(self.request("/notes/test"), expected)
        api = self.info("api")["Id"]
        sql = [
            "exec",
            "-T",
            "db",
            "psql",
            "-U",
            "notes",
            "-d",
            "notes",
            "-v",
            "ON_ERROR_STOP=1",
            "-c",
        ]
        self.compose(*sql, "ALTER TABLE notes RENAME TO hidden")
        self.request("/ready", 503)
        self.request("/live")
        self.compose(*sql, "ALTER TABLE hidden RENAME TO notes")
        self.compose("stop", "db")
        self.request("/live")
        self.request("/ready", 503)
        self.request("/notes/test", 503, content="lost?")
        self.compose("up", "-d", "--force-recreate", "--wait", "db")
        self.request("/ready", wait=20)
        self.assertEqual(self.info("api")["Id"], api)
        self.assertEqual(self.request("/notes/test"), expected)

    def test_lab3_gateway_browser_and_recovery(self):
        self.stack(3)
        self.run_cmd("sh", "tests/acceptance.sh")
        gateway, api, db = [self.info(s) for s in ("gateway", "api", "db")]
        front, both, back = [set(s["NetworkSettings"]["Networks"]) for s in (gateway, api, db)]
        self.assertTrue(front and back and front.isdisjoint(back))
        self.assertEqual(front | back, both)
        for service in (api, db):
            self.assertFalse(any(service["NetworkSettings"]["Ports"].values()))
            self.assertTrue(
                any(m["Destination"].startswith("/run/secrets/") for m in service["Mounts"])
            )
        self.assertFalse(
            any(m["Destination"].startswith("/run/secrets/") for m in gateway["Mounts"])
        )
        self.assertTrue(
            any(
                m["Destination"].startswith("/etc/nginx") and not m["RW"] for m in gateway["Mounts"]
            )
        )
        self.assertEqual(gateway["NetworkSettings"]["Ports"]["80/tcp"][0]["HostIp"], "127.0.0.1")
        for service in (gateway, api, db):
            self.assertNotIn(self.password, json.dumps(service["Config"]))
            self.assertNotIn(
                self.password,
                self.run_cmd("docker", "image", "history", "--no-trunc", service["Image"]),
            )
        db_ip = next(iter(db["NetworkSettings"]["Networks"].values()))["IPAddress"]
        for host in ("db", db_ip):
            probe = self.compose(
                "exec", "-T", "gateway", "nc", "-z", "-w", "2", host, "5432", check=False
            )
            self.assertNotEqual(probe.returncode, 0)
        self.compose("exec", "-T", "gateway", "nc", "-z", "-w", "2", "api", "8000")
        # Probe the reverse edges in the DB namespace without installing tools there.
        probe = [
            "docker",
            "run",
            "--rm",
            "--memory=64m",
            "--cpus=0.5",
            "--network",
            "container:" + db["Id"],
            "nginx:1.29.6-alpine",
            "nc",
            "-z",
            "-w",
            "2",
        ]
        self.run_cmd(*probe, "api", "8000")
        gateway_ip = next(iter(gateway["NetworkSettings"]["Networks"].values()))["IPAddress"]
        for target in ("gateway", gateway_ip):
            self.assertNotEqual(self.run_cmd(*probe, target, "80", check=False).returncode, 0)
        self.compose(
            "exec",
            "-T",
            "api",
            "python",
            "-c",
            "import socket; socket.create_connection(('gateway',80),2).close()",
        )
        self.compose(
            "exec",
            "-T",
            "api",
            "python",
            "-c",
            "import socket; socket.create_connection(('db',5432),2)",
        )
        with sync_playwright() as p:
            browser = p.chromium.launch()
            page = browser.new_page()
            page.set_default_timeout(6000)
            page.goto(self.url)
            page.locator("input").fill("browser")
            for value in ("第一筆", "<script>never()</script>"):
                page.locator("textarea").fill(value)
                page.get_by_role("button", name="儲存").click()
                page.get_by_text("已儲存", exact=True).wait_for()
                page.reload()
                page.locator("input").fill("browser")
                page.get_by_role("button", name="讀取").click()
                page.get_by_text("已讀取", exact=True).wait_for()
                self.assertEqual(page.locator("textarea").input_value(), value)
            browser.close()
        for i in range(5):
            self.request(f"/api/notes/k{i}", content=f"內容 {i}")
        self.compose("stop", "db")
        self.request("/api/live")
        self.request("/api/ready", 503)
        self.request("/api/notes/k0", 503)
        self.compose("start", "db")
        self.request("/api/ready", wait=25)
        self.assertEqual(self.info("api")["Id"], api["Id"])
        self.compose("stop", "api")
        self.request("/api/live", 502, wait=10)
        self.request("/")
        self.compose("up", "-d", "--force-recreate", "--no-deps", "--wait", "api")
        self.request("/api/ready", wait=20)
        self.compose("down")
        self.compose("up", "-d", "--wait", "--wait-timeout", "90")
        for i in range(5):
            self.assertEqual(self.request(f"/api/notes/k{i}")["content"], f"內容 {i}")
        self.run_cmd("sh", "scripts/backup.sh", "copy.dump")
        self.assertTrue((self.root / "copy.dump").stat().st_size)
        self.assertTrue(
            self.run_cmd("sh", "scripts/backup.sh", "copy.dump", check=False).returncode
        )
        restore = "ldrestore-" + self.name
        self.addCleanup(self.compose, "-p", restore, "down", "-v")
        for target in (self.name, "invalid/dir"):
            self.assertTrue(
                self.run_cmd(
                    "sh", "scripts/restore.sh", "copy.dump", target, check=False
                ).returncode
            )
        self.run_cmd("sh", "scripts/restore.sh", "copy.dump", restore)
        restored_id = self.compose("-p", restore, "ps", "-q", "db")
        restored_db = json.loads(self.run_cmd("docker", "inspect", restored_id))[0]

        def volume(container):
            return next(
                m["Name"]
                for m in container["Mounts"]
                if m["Destination"] == "/var/lib/postgresql/data"
            )

        self.assertNotEqual(volume(db), volume(restored_db))
        self.assertTrue(
            self.run_cmd("sh", "scripts/restore.sh", "copy.dump", restore, check=False).returncode
        )
        query = [
            "exec",
            "-T",
            "db",
            "psql",
            "-U",
            "notes",
            "-d",
            "notes",
            "-Atc",
            "SELECT json_agg(notes ORDER BY key) FROM notes",
        ]
        rows = json.loads(self.compose(*query))
        self.assertGreaterEqual(len(rows), 6)
        self.assertEqual(rows, json.loads(self.compose("-p", restore, *query)))
        self.request("/api/ready")
        for mode in ("dev", "deploy"):
            flags = ["-f", "compose.yaml", "-f", f"compose.{mode}.yaml"]
            self.compose(*flags, "up", "-d", "--wait", "--wait-timeout", "90")
            source = self.root / "api/app.py"
            original = source.read_text()
            marker = f"/probe-{mode}"
            source.write_text(
                original + f"\n@app.get('{marker}')\ndef probe():\n    return dict(ok=True)\n"
            )
            if mode == "dev":
                self.request("/api" + marker, wait=15)
            else:
                self.request("/api" + marker, 404)
                before = self.info("api")
                self.compose(*flags, "build", "api")
                self.compose(
                    *flags,
                    "up",
                    "-d",
                    "--no-deps",
                    "--force-recreate",
                    "--wait",
                    "--wait-timeout",
                    "90",
                    "api",
                )
                after = self.info("api")
                self.assertNotEqual(before["Id"], after["Id"], "API container was reused")
                self.assertNotEqual(before["Image"], after["Image"], "API image was reused")
                deployed = self.compose(*flags, "exec", "-T", "api", "cat", "/app/app.py")
                self.assertEqual(deployed, source.read_text().strip())
                self.request("/api" + marker, wait=15)
            source.write_text(original)

    def test_lab2_cli_before_compose(self):
        """COURSE-4. Named network alias and volume survive DB replacement."""
        export(2, self.root, "--solution")
        self.env.update(LD_PROJECT=self.name)
        (self.root / ".env").write_text(f"DB_PASSWORD={self.password}\n")
        script = ("sh", "scripts/manual.sh")
        self.assertEqual(self.run_cmd(*script, "invalid", check=False).returncode, 2)
        self.addCleanup(self.run_cmd, *script, "down")
        self.run_cmd(*script, "up", timeout=360)
        self.request("/ready", wait=30)
        self.request("/notes/manual", content="original")
        other = self.root.parent / "other"
        export(2, other, "--solution")
        (other / ".env").write_text("DB_PASSWORD=other-fixture\n")
        for action in ("up", "recreate", "down"):
            attempt = subprocess.run(
                [*script, action], cwd=other, env=self.env, capture_output=True, timeout=30
            )
            if action != "down":
                self.assertNotEqual(attempt.returncode, 0, action)
            self.assertEqual(self.request("/notes/manual")["content"], "original")
        self.run_cmd(*script, "recreate")
        self.request("/ready", wait=30)
        self.assertEqual(self.request("/notes/manual")["content"], "original")
        self.run_cmd(*script, "down")

    def test_lab2_delayed_start(self):
        """COURSE-4. Run three fresh starts per condition, keep the same volume."""
        self.stack(2)
        self.compose("down")
        for mode in ("started", "healthy"):
            output = self.run_cmd("sh", "tests/measure.sh", mode, timeout=240)
            rows = [line.split(",") for line in output.splitlines() if line.startswith(mode + ",")]
            self.assertEqual(len(rows), 3, output)
            for index, row in enumerate(rows, 1):
                label, trial, db, sql, api, ready, outage = row
                self.assertEqual((label, int(trial)), (mode, index))
                self.assertGreaterEqual(int(sql) - int(db), 9)
                self.assertGreaterEqual(int(ready), int(api))
                self.assertIn(outage, ("yes", "no"))
                if mode == "healthy":
                    self.assertGreaterEqual(int(api) - int(db), 9)
                else:
                    self.assertEqual(outage, "yes")

    def test_lab1_lifecycle(self):
        """COURSE-3. Observe writable layers before and after replacement."""
        self.root.mkdir()

        def docker(*args, **kwargs):
            return self.run_cmd("docker", *args, **kwargs)

        def start(suffix):
            return docker(
                "run",
                "--name",
                self.name + suffix,
                "-dit",
                "--memory=128m",
                "--cpus=0.5",
                "--network",
                "none",
                "ubuntu:24.04",
                "bash",
            )

        original = start("")
        self.addCleanup(docker, "rm", "-f", self.name)
        docker("exec", original, "sh", "-c", "echo 'persistent?' > /experiment.txt")
        self.assertIn("/experiment.txt", docker("diff", original))
        docker("stop", "-t", "2", original)
        self.assertNotEqual(docker("exec", original, "true", check=False).returncode, 0)
        for action in ("start", "restart"):
            docker(action, original)
            self.assertEqual(docker("exec", original, "cat", "/experiment.txt"), "persistent?")
        peer = start("-peer")
        self.addCleanup(docker, "rm", "-f", peer)
        docker("exec", peer, "test", "!", "-e", "/experiment.txt")
        docker("rm", "-f", original)
        new = start("")
        self.assertNotEqual(new, original)
        docker("exec", new, "test", "!", "-e", "/experiment.txt")
        self.assertEqual(
            docker("inspect", "-f", "{{.HostConfig.Memory}} {{.HostConfig.NanoCpus}}", new),
            "134217728 500000000",
        )

    def test_lab1_build_cache(self):
        """COURSE-3. Compare installation cache hits with a unique baseline."""
        import re

        export(1, self.root, "--solution")
        app = self.root / "app.py"
        deps = self.root / "requirements.txt"
        source = app.read_text()
        deps.write_text(deps.read_text() + f"# {self.name}\n")
        for scenario, expected in [
            ("cold", (False, False)),
            ("warm", (True, True)),
            ("source", (False, True)),
            ("dependency", (False, False)),
        ]:
            app.write_text(source + ("# edit\n" if scenario == "source" else ""))
            if scenario == "dependency":
                deps.write_text(deps.read_text() + "colorama==0.4.6\n")
            hits = []
            for file in ("Dockerfile.naive", "Dockerfile"):
                flags = ["--no-cache"] if scenario == "cold" else []
                result = self.run_cmd(
                    "docker",
                    "build",
                    "--progress=plain",
                    "--output=type=cacheonly",
                    *flags,
                    "-f",
                    file,
                    ".",
                    check=False,
                    timeout=300,
                )
                log = result.stdout + result.stderr
                self.assertEqual(result.returncode, 0, log[-1200:])
                step = re.search(r"(?m)^(#\d+) .*RUN python -m pip install", log)
                self.assertIsNotNone(step, log[-1200:])
                hits.append(f"{step[1]} CACHED" in log)
            self.assertEqual(tuple(hits), expected, scenario)

    def test_lab2_storage_matrix(self):
        """COURSE-4. Check independent layers, shared volume, bind and masking."""
        self.root.mkdir()
        data = self.root / "bind"
        data.mkdir()
        self.run_cmd("docker", "volume", "create", self.name)
        self.addCleanup(self.run_cmd, "docker", "volume", "rm", self.name)
        for i, location in enumerate(("", self.name, str(data))):
            flags = ["-v", location + ":/data"] if location else []

            def start(name, flags=flags):
                cid = self.run_cmd(
                    "docker",
                    "run",
                    "--memory=128m",
                    "--cpus=0.5",
                    "--network",
                    "none",
                    "-d",
                    "--name",
                    name,
                    *flags,
                    "ubuntu:24.04",
                    "sleep",
                    "infinity",
                )
                self.addCleanup(self.run_cmd, "docker", "rm", "-f", cid, check=False)
                return cid

            def execute(cid, cmd):
                return self.run_cmd("docker", "exec", cid, "sh", "-c", cmd)

            first = start(self.name + str(i))
            execute(first, "mkdir -p /data && echo first > /data/test.txt")
            self.run_cmd("docker", "stop", first)
            self.run_cmd("docker", "start", first)
            self.assertEqual(execute(first, "cat /data/test.txt"), "first")
            self.run_cmd("docker", "rm", "-f", first)
            new = start(self.name + str(i))
            check = "if test -f /data/test.txt; then cat /data/test.txt; else echo none; fi"
            self.assertEqual(execute(new, check), "first" if location else "none")
            peer = start(self.name + str(i) + "-peer")
            execute(peer, "mkdir -p /data && echo second > /data/test.txt")
            self.assertEqual(execute(new, check), "second" if location else "none")
        self.assertEqual((data / "test.txt").read_text(), "second\n")
        empty = self.root / "empty"
        empty.mkdir()
        cmd = ["docker", "run", "--rm", "--network", "none", "--memory=128m", "--cpus=0.5"]
        self.run_cmd(
            *cmd,
            "-v",
            f"{empty}:/usr/share/doc:ro",
            "ubuntu:24.04",
            "sh",
            "-c",
            'test -z "$(ls /usr/share/doc)" && ! touch /usr/share/doc/check',
        )
        self.run_cmd(*cmd, "ubuntu:24.04", "sh", "-c", 'test -n "$(ls /usr/share/doc)"')

    def test_lab2_network_controls(self):
        """COURSE-4. DNS and direct IP before and after joining a second bridge."""
        self.root.mkdir()

        def docker(*args, **kw):
            return self.run_cmd("docker", *args, **kw)

        a, b, web, client = [self.name + x for x in ("-a", "-b", "-web", "-client")]
        for net in (a, b):
            docker("network", "create", *(["--internal"] if net == b else []), net)
            self.addCleanup(docker, "network", "rm", net)
        common = ["run", "-d", "--cpus=0.5", "--memory=128m"]
        docker(*common, "--network", a, "--name", web, "nginx:1.29.6-alpine")
        self.addCleanup(docker, "rm", "-f", web)
        ip = docker(
            "inspect", "-f", "{{range .NetworkSettings.Networks}}{{.IPAddress}}{{end}}", web
        )
        for network in (a, b):
            name = client + network[-1]
            docker(
                *common,
                "--network",
                network,
                "--name",
                name,
                "--entrypoint",
                "sleep",
                "curlimages/curl:8.18.0",
                "3600",
            )
            self.addCleanup(docker, "rm", "-f", name)
            for target in (web, ip):
                result = docker(
                    "exec",
                    name,
                    "curl",
                    "--noproxy",
                    "*",
                    "-fsSI",
                    "--max-time",
                    "3",
                    "http://" + target,
                    check=False,
                )
                self.assertEqual(result.returncode == 0, network == a, (target, result.stderr))
        docker("network", "connect", a, client + "b")
        for target in (web, ip):
            docker(
                "exec",
                client + "b",
                "curl",
                "--noproxy",
                "*",
                "-fsSI",
                "--max-time",
                "3",
                "http://" + target,
            )
        self.request("/", 0)
        docker("rm", "-f", web)
        docker(
            *common,
            "--network",
            a,
            "--name",
            web,
            "-p",
            "127.0.0.1:" + self.port + ":80",
            "nginx:1.29.6-alpine",
        )
        self.assertIn(b"nginx", self.request("/", wait=10))

    def test_transfer(self):
        """COURSE-1/6. Run the unseen exercise verbatim with a separate state directory."""
        code = Path("transfer.md").read_text().split("```python\n")[1].split("```")[0]
        self.root.mkdir()
        source = self.root / "board.py"
        source.write_text(code)
        state = self.root / "data"
        state.mkdir()
        for index, mode in enumerate(("ro", "rw", "rw")):
            cid = self.start_fixture(
                "board-" + str(index),
                "--cpus=0.5",
                "--memory=96m",
                "-p",
                "127.0.0.1:" + self.port + ":7070",
                "-v",
                f"{source}:/board.py:ro",
                "-v",
                f"{state}:/state:{mode}",
                "python:3.13.12-slim-bookworm",
                "python",
                "/board.py",
            )
            self.assertEqual(self.request("/live", wait=10, raw=True), b"online")
            if index < 2:
                self.request("/status", 404)
                self.request("/status", 503 if mode == "ro" else 204, method="POST")
            else:
                self.assertEqual(self.request("/status", raw=True), b"checked in")
            self.run_cmd("docker", "rm", "-f", cid)

    def test_failed_publish_cleanup(self):
        """CHECK-2. A failed start must not leave a created container or affect its peer."""
        self.root.mkdir()
        args = (
            "--memory=128m",
            "--cpus=0.5",
            "-p",
            "127.0.0.1:" + self.port + ":80",
            "nginx:1.29.6-alpine",
        )
        original = self.start_fixture("owner", *args)
        self.assertIn(b"nginx", self.request("/", wait=10))
        with self.assertRaises(AssertionError):
            self.start_fixture("collision", *args)
        self.assertEqual(
            self.run_cmd("docker", "ps", "-aq", "--filter", "name=" + self.name + "-collision"), ""
        )
        self.assertEqual(
            self.run_cmd("docker", "inspect", "-f", "{{.State.Running}}", original), "true"
        )

    def test_lab1_faults(self):
        """COURSE-3. Isolate startup, dependency, binding and stale-source symptoms."""
        export(1, self.root, "--solution")
        self.run_cmd("docker", "build", "-t", self.name, ".", timeout=360)
        self.addCleanup(self.run_cmd, "docker", "image", "rm", self.name)
        bounded = ["--cpus=0.5", "--memory=128m"]
        # The host source changes while both containers still run the built copy.
        source = self.root / "app.py"
        source.write_text(source.read_text().replace("Hello Docker", "changed"))
        request = "from urllib.request import urlopen; print(urlopen('http://127.0.0.1:8000/',timeout=2).read())"
        bound = self.start_fixture(
            "loopback",
            *bounded,
            "-p",
            f"127.0.0.1:{self.port}:8000",
            self.name,
            "python",
            "-c",
            "from app import app; app.run(host='127.0.0.1',port=8000)",
        )
        for _ in range(12):
            result = self.run_cmd("docker", "exec", bound, "python", "-c", request, check=False)
            if result.returncode == 0:
                break
            time.sleep(0.25)
        self.assertIn("Hello Docker", result.stdout)
        self.request("/live", 0)
        self.run_cmd("docker", "rm", "-f", bound)
        good = self.start_fixture(
            "working", *bounded, "-p", f"127.0.0.1:{self.port}:8000", self.name
        )
        self.request("/live", wait=15)
        self.assertEqual(json.loads(self.request("/"))["message"], "Hello Docker")
        for command, evidence in [
            (["python", "missing.py"], "can't open file"),
            (
                ["sh", "-c", "python -m pip uninstall -y Flask && exec python app.py"],
                "No module named 'flask'",
            ),
        ]:
            result = self.run_cmd(
                "docker",
                "run",
                "--rm",
                "--network",
                "none",
                *bounded,
                self.name,
                *command,
                check=False,
            )
            self.assertNotEqual(result.returncode, 0)
            self.assertIn(evidence, result.stderr)
        self.assertEqual(
            self.run_cmd("docker", "inspect", "-f", "{{.State.Running}}", good), "true"
        )

    def test_lab2_faults(self):
        """COURSE-4. Deliberate mistakes must have distinguishable, reproducible evidence."""
        self.stack(2)
        self.request("/notes/control", content="keep")
        api, db = self.info("api"), self.info("db")
        check = "from app import app; c=app.test_client(); print(c.get('/live').status_code,c.get('/ready').status_code)"
        for option in ("DB_HOST=localhost", "DB_PASSWORD=deliberately-wrong"):
            self.assertEqual(
                self.compose("exec", "-T", "-e", option, "api", "python", "-c", check), "200 503"
            )
        self.assertEqual(
            self.run_cmd(
                "docker",
                "run",
                "--rm",
                "--network",
                "none",
                "--cpus=0.5",
                "--memory=128m",
                "-e",
                "DB_PASSWORD=fixture",
                api["Image"],
                "python",
                "-c",
                check,
            ),
            "200 503",
        )
        wrong = self.compose(
            "exec", "-T", "db", "pg_isready", "-h", "127.0.0.1", "-p", "5433", check=False
        )
        self.assertEqual(wrong.returncode, 2)
        self.compose("exec", "-T", "db", "pg_isready", "-h", "127.0.0.1", "-p", "5432")
        # Inspect mount destinations on a new DB fixture. Never reattach the live volume.
        vol = self.name + "-misplaced"
        self.run_cmd("docker", "volume", "create", vol)
        self.addCleanup(self.run_cmd, "docker", "volume", "rm", vol)
        probe = self.run_cmd(
            "docker",
            "create",
            "--network",
            "none",
            "--memory=384m",
            "--cpus=1",
            "-v",
            vol + ":/wrong",
            db["Image"],
        )
        self.addCleanup(self.run_cmd, "docker", "rm", "-fv", probe)
        info = json.loads(self.run_cmd("docker", "inspect", probe))[0]
        mounts = {m["Destination"]: m["Name"] for m in info["Mounts"]}
        self.assertEqual(mounts["/wrong"], vol)
        self.assertNotEqual(mounts["/var/lib/postgresql/data"], vol)
        self.assertEqual(self.request("/notes/control")["content"], "keep")
