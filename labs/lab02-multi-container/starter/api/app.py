"""Notes API shared by the CLI, Compose and gateway exercises."""

import os
from pathlib import Path

import psycopg
from flask import Flask, request

app = Flask(__name__)
type Response = dict[str, str] | tuple[dict[str, str], int]


def _connect() -> psycopg.Connection:
    # Read the secret on each new connection. A missing grant must never
    # silently switch to a different password.
    file = os.getenv("DB_PASSWORD_FILE")
    password = Path(file).read_text().rstrip("\r\n") if file else os.getenv("DB_PASSWORD")
    return psycopg.connect(
        host=os.getenv("DB_HOST", "db"),
        port=os.getenv("DB_PORT", "5432"),
        dbname=os.getenv("DB_NAME", "notes"),
        user=os.getenv("DB_USER", "notes"),
        password=password,
        connect_timeout=2,
        options="-c statement_timeout=2500",
    )


@app.errorhandler(psycopg.Error)
@app.errorhandler(OSError)
def unavailable(error: Exception) -> Response:
    """Return a retryable status without leaking connection parameters."""
    app.logger.warning("Database unavailable (%s)", type(error).__name__)
    return {"error": "database unavailable"}, 503


@app.get("/live")
def live() -> Response:
    """Check HTTP processing even while the database is offline."""
    return {"status": "ok"}


@app.get("/ready")
def ready() -> Response:
    """Check authentication, schema and read access, including an empty table."""
    with _connect() as conn:
        conn.execute("SELECT key, content FROM notes LIMIT 0")
    return {"status": "ready"}


@app.get("/notes/<key>")
def read_note(key: str) -> Response:
    """Look up one key or return 404 when no such row exists."""
    if "\x00" in key:
        return {"error": "invalid key"}, 400
    with _connect() as conn:
        row = conn.execute("SELECT content FROM notes WHERE key = %s", (key,)).fetchone()
    if row is None:
        return {"error": "note not found"}, 404
    return {"key": key, "content": row[0]}


@app.put("/notes/<key>")
def write_note(key: str) -> Response:
    """Atomically upsert JSON string content. Reject invalid text before writing."""
    data = request.get_json(silent=True)
    content = data.get("content") if isinstance(data, dict) else None
    if not isinstance(content, str) or "\x00" in content or "\x00" in key:
        return {"error": "expected text key and string content"}, 400
    try:
        content.encode("utf-8")
    except UnicodeEncodeError:
        return {"error": "invalid Unicode"}, 400
    with _connect() as conn:
        conn.execute(
            "INSERT INTO notes (key, content) VALUES (%s, %s) "
            "ON CONFLICT (key) DO UPDATE SET content = EXCLUDED.content",
            (key, content),
        )
    return {"key": key, "content": content}


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8000)
