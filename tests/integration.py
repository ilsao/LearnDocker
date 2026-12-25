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
    def setUp(self):
        self.name = "ldtest-" + secrets.token_hex(5)
        self.port = free_port()
        self.url = "http://127.0.0.1:" + self.port
        self.env = {k: os.environ[k] for k in ("HOME", "PATH", "DOCKER_CONFIG") if k in os.environ}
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

    def stack(self, lab):
        export(lab, self.root, "--solution")
        if lab == 2:
            (self.root / ".env").write_text(f"DB_PASSWORD={self.password}\n")
        else:
            (self.root / "secrets").mkdir()
            (self.root / "secrets/db_password").write_text(self.password + "\n")
        self.compose("config", "-q")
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

    def request(self, path, status=200, content=None, wait=0):
        data = json.dumps({"content": content}).encode() if content is not None else None
        req = Request(
            self.url + path,
            data,
            {"Content-Type": "application/json"},
            method="PUT" if data is not None else "GET",
        )
        deadline = time.monotonic() + wait
        while True:
            try:
                with self.client.open(req, timeout=6) as response:
                    code, body = response.status, response.read()
            except HTTPError as error:
                code, body = error.code, error.read()
            except OSError:
                code, body = 0, b""
            if code == status or time.monotonic() >= deadline:
                break
            time.sleep(0.25)
        self.assertEqual(code, status, path)
        self.assertNotIn(self.password.encode(), body)
        if code == 200 and path != "/":
            return json.loads(body)
        return body

    def test_lab1_identity_and_config(self):
        export(1, self.root, "--solution")
        self.run_cmd("docker", "build", "-t", self.name, ".", timeout=360)
        self.addCleanup(self.run_cmd, "docker", "image", "rm", self.name)
        for index, message in enumerate(("Hello Docker", "Hello A", "Hello B")):
            name = self.name + str(index)
            args = ["-e", "APP_MESSAGE=" + message] if index else []
            self.run_cmd(
                "docker",
                "run",
                "--name",
                name,
                "--memory=128m",
                "--cpus=0.5",
                "-dp",
                f"127.0.0.1:{self.port}:8000",
                *args,
                self.name,
            )
            self.addCleanup(self.run_cmd, "docker", "rm", "-f", name)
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
                self.compose(*flags, "up", "-d", "--build", "--wait", "--wait-timeout", "90")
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
