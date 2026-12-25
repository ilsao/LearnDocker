"""Lab 1. Inspect process identity and runtime configuration over HTTP."""

import os
import socket

from flask import Flask

app = Flask(__name__)


@app.get("/")
def index() -> dict[str, str | int]:
    """Return this process's message, container hostname and PID."""
    return {
        "message": os.getenv("APP_MESSAGE", "Hello Docker"),
        "hostname": socket.gethostname(),
        "pid": os.getpid(),
    }


@app.get("/live")
def live() -> dict[str, str]:
    """Report that this HTTP process accepts requests."""
    return {"status": "ok"}


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8000)
