from __future__ import annotations

import sqlite3
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_DB_PATH = PROJECT_ROOT / "data" / "retazos.sqlite"
RAG_SCHEMA_PATH = PROJECT_ROOT / "rag_sql_demo" / "sql" / "rag_schema.sql"


def connect(db_path: str | Path = DEFAULT_DB_PATH) -> sqlite3.Connection:
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def apply_rag_schema(conn: sqlite3.Connection) -> None:
    conn.executescript(RAG_SCHEMA_PATH.read_text())
    conn.commit()
