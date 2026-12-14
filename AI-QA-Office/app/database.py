import json
import sqlite3
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path
from typing import Iterator


ROOT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT_DIR / "data"
DATABASE_PATH = DATA_DIR / "ai_qa_office.db"


def _connect() -> sqlite3.Connection:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(DATABASE_PATH, timeout=10)
    connection.row_factory = sqlite3.Row
    return connection


@contextmanager
def _connection() -> Iterator[sqlite3.Connection]:
    connection = _connect()
    try:
        with connection:
            yield connection
    finally:
        connection.close()


def initialize_database() -> None:
    with _connection() as connection:
        connection.execute(
            """CREATE TABLE IF NOT EXISTS analyses (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                story TEXT NOT NULL,
                created_at TEXT NOT NULL,
                source TEXT NOT NULL CHECK (source IN ('demo', 'gemini')),
                results_json TEXT NOT NULL,
                request_id TEXT
            )"""
        )
        columns = {
            row["name"]
            for row in connection.execute("PRAGMA table_info(analyses)").fetchall()
        }
        if "request_id" not in columns:
            connection.execute("ALTER TABLE analyses ADD COLUMN request_id TEXT")
        connection.execute(
            "CREATE UNIQUE INDEX IF NOT EXISTS idx_analyses_request_id "
            "ON analyses (request_id) WHERE request_id IS NOT NULL"
        )
    from app.qa_repository import initialize_schema

    initialize_schema()


def _row_to_analysis(row: sqlite3.Row) -> dict:
    return {
        "id": row["id"],
        "title": row["title"],
        "story": row["story"],
        "created_at": row["created_at"],
        "source": row["source"],
        "request_id": row["request_id"],
        "results": json.loads(row["results_json"]),
    }


def get_analysis_by_request_id(request_id: str) -> dict | None:
    with _connection() as connection:
        row = connection.execute(
            "SELECT id, title, story, created_at, source, request_id, results_json "
            "FROM analyses WHERE request_id = ?",
            (request_id,),
        ).fetchone()
    return _row_to_analysis(row) if row is not None else None


def save_analysis(
    title: str,
    story: str,
    source: str,
    results: dict,
    request_id: str | None = None,
) -> dict:
    if request_id:
        existing = get_analysis_by_request_id(request_id)
        if existing is not None:
            return existing
    created_at = datetime.now(UTC).isoformat()
    try:
        with _connection() as connection:
            cursor = connection.execute(
                "INSERT INTO analyses "
                "(title, story, created_at, source, results_json, request_id) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                (
                    title,
                    story,
                    created_at,
                    source,
                    json.dumps(results, ensure_ascii=False),
                    request_id,
                ),
            )
            row_id = cursor.lastrowid
    except sqlite3.IntegrityError:
        if request_id:
            existing = get_analysis_by_request_id(request_id)
            if existing is not None:
                return existing
        raise
    return {
        "id": row_id,
        "title": title,
        "story": story,
        "created_at": created_at,
        "source": source,
        "request_id": request_id,
        "results": results,
    }


def list_analyses(limit: int = 20) -> list[dict]:
    with _connection() as connection:
        rows = connection.execute(
            "SELECT id, title, story, created_at, source, request_id, results_json "
            "FROM analyses ORDER BY id DESC LIMIT ?",
            (limit,),
        ).fetchall()
    return [
        _row_to_analysis(row)
        for row in rows
    ]


def get_analysis(analysis_id: int) -> dict | None:
    with _connection() as connection:
        row = connection.execute(
            "SELECT id, title, story, created_at, source, request_id, results_json "
            "FROM analyses WHERE id = ?",
            (analysis_id,),
        ).fetchone()
    if row is None:
        return None
    return _row_to_analysis(row)
