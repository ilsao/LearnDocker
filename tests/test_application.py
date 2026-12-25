"""APP-1 through APP-3. No database or real credentials needed."""

import os
import runpy
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import psycopg


class Application(unittest.TestCase):
    def test_app1_runtime_identity(self):
        app = runpy.run_path("labs/lab01-container-fundamentals/starter/app.py")["app"]
        client = app.test_client()
        with patch.dict(os.environ, {}, clear=True):
            data = client.get("/").get_json()
            self.assertEqual(data["message"], "Hello Docker")
            self.assertTrue(data["hostname"])
            self.assertEqual(data["pid"], os.getpid())
            os.environ["APP_MESSAGE"] = "Hello A"
            self.assertEqual(client.get("/").get_json()["message"], "Hello A")
            self.assertEqual(client.get("/live").get_json(), {"status": "ok"})

    def notes(self):
        app = runpy.run_path("labs/lab02-multi-container/starter/api/app.py")["app"]
        app.testing = True
        return app.test_client()

    @patch("psycopg.connect")
    def test_app2_invalid_payloads_never_write(self, connect):
        client = self.notes()
        for payload in ({}, [], True, {"content": 2}, {"content": None}, {"content": "a\x00b"}):
            with self.subTest(payload=payload):
                self.assertEqual(client.put("/notes/k", json=payload).status_code, 400)
        self.assertEqual(
            client.put("/notes/k", data="{", content_type="application/json").status_code, 400
        )
        self.assertEqual(client.put("/notes/k", data="text").status_code, 400)
        connect.assert_not_called()

    @patch("psycopg.connect")
    def test_app3_liveness_outage_reconnect_and_secrets(self, connect):
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, {}, clear=True):
            path = Path(tmp) / "pw"
            path.write_text("test-fixture\n")
            os.environ.update(
                DB_PASSWORD_FILE=str(path),
                DB_PASSWORD="wrong",
                DB_HOST="db",
                DB_PORT="5444",
                DB_USER="student",
                DB_NAME="notes",
            )
            client = self.notes()
            connect.side_effect = psycopg.OperationalError("private-failure-text")
            self.assertEqual(client.get("/live").status_code, 200)
            connect.assert_not_called()
            for response in (
                client.get("/ready"),
                client.get("/notes/x"),
                client.put("/notes/x", json={"content": ""}),
            ):
                self.assertEqual(response.status_code, 503)
                self.assertNotIn(b"private-failure-text", response.data)
                self.assertNotIn(b"test-fixture", response.data)
            kwargs = connect.call_args.kwargs
            self.assertEqual(kwargs["password"], "test-fixture")
            self.assertEqual(
                (kwargs["host"], int(kwargs["port"]), kwargs["user"], kwargs["dbname"]),
                ("db", 5444, "student", "notes"),
            )
            self.assertTrue(0 < kwargs["connect_timeout"] <= 5)
            connect.side_effect = None
            self.assertEqual(client.get("/ready").status_code, 200)
            path.unlink()
            self.assertEqual(client.get("/ready").status_code, 503)
            del os.environ["DB_PASSWORD_FILE"]
            self.assertEqual(client.get("/ready").status_code, 200)
            self.assertEqual(connect.call_args.kwargs["password"], "wrong")
