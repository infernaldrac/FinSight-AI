"""SQLite document catalogue and chunk storage."""
import json
import sqlite3
from contextlib import contextmanager
from pathlib import Path

from .config import DATA_DIR


@contextmanager
def database(root: Path = DATA_DIR):
    root.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(root / "catalogue.sqlite3")
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    connection.executescript("""
        CREATE TABLE IF NOT EXISTS documents (
            id TEXT PRIMARY KEY, ticker TEXT NOT NULL, metadata TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS chunks (
            id TEXT PRIMARY KEY, document_id TEXT NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
            metadata TEXT NOT NULL
        );
        CREATE INDEX IF NOT EXISTS documents_ticker ON documents(ticker);
        CREATE INDEX IF NOT EXISTS chunks_document ON chunks(document_id);
        CREATE TABLE IF NOT EXISTS analyses (
            document_id TEXT NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
            kind TEXT NOT NULL, result TEXT NOT NULL, PRIMARY KEY(document_id, kind)
        );
    """)
    try:
        with connection:
            yield connection
    finally:
        connection.close()


def save_document(doc: dict, chunks: list[dict], root: Path = DATA_DIR):
    with database(root) as db:
        db.execute("DELETE FROM documents WHERE id=?", (doc["id"],))
        db.execute("INSERT INTO documents VALUES (?, ?, ?)",
                   (doc["id"], doc["ticker"], json.dumps(doc)))
        db.executemany("INSERT INTO chunks VALUES (?, ?, ?)",
                       [(c["id"], doc["id"], json.dumps(c)) for c in chunks])


def documents(ticker: str | None = None, root: Path = DATA_DIR) -> list[dict]:
    with database(root) as db:
        rows = db.execute("SELECT metadata FROM documents WHERE ticker=?", (ticker,)) if ticker else db.execute("SELECT metadata FROM documents")
        return sorted((json.loads(r[0]) for r in rows), key=lambda d: d["filing_date"], reverse=True)


def chunks_for(ticker: str, root: Path = DATA_DIR) -> list[dict]:
    with database(root) as db:
        rows = db.execute("SELECT c.metadata FROM chunks c JOIN documents d ON c.document_id=d.id WHERE d.ticker=?", (ticker,))
        return [json.loads(row[0]) for row in rows]


def save_analysis(document_id: str, kind: str, result: dict, root: Path = DATA_DIR):
    with database(root) as db:
        db.execute("INSERT OR REPLACE INTO analyses VALUES (?, ?, ?)",
                   (document_id, kind, json.dumps(result)))


def get_analysis(document_id: str, kind: str, root: Path = DATA_DIR):
    with database(root) as db:
        row = db.execute("SELECT result FROM analyses WHERE document_id=? AND kind=?", (document_id, kind)).fetchone()
        return json.loads(row[0]) if row else None
