from __future__ import annotations

import argparse
import sqlite3
from collections.abc import Iterable

from .db import DEFAULT_DB_PATH, connect
from .text import fts_query


SEARCH_SQL = """
SELECT
    c.id,
    c.source_table,
    c.source_pk,
    c.document_type,
    c.title,
    c.chunk_text,
    c.tags_text,
    c.metadata_json,
    bm25(rag_chunks_fts) AS score,
    snippet(rag_chunks_fts, 1, '[', ']', '...', 24) AS snippet
FROM rag_chunks_fts
JOIN rag_chunks c ON c.id = rag_chunks_fts.rowid
WHERE rag_chunks_fts MATCH :query
  AND c.visibility_scope = :visibility_scope
ORDER BY score
LIMIT :top_k
"""


def search(conn: sqlite3.Connection, question: str, top_k: int = 8, visibility_scope: str = "public") -> list[sqlite3.Row]:
    query = fts_query(question)
    return conn.execute(SEARCH_SQL, {"query": query, "top_k": top_k, "visibility_scope": visibility_scope}).fetchall()


def format_hit(hit: sqlite3.Row) -> str:
    return f"[{hit['source_table']}:{hit['source_pk']}] {hit['title']}\n{hit['chunk_text']}"


def main(argv: Iterable[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Retrieve public RAG chunks with SQLite FTS5.")
    parser.add_argument("question")
    parser.add_argument("--db", default=str(DEFAULT_DB_PATH))
    parser.add_argument("--top-k", type=int, default=8)
    args = parser.parse_args(argv)
    conn = connect(args.db)
    rows = search(conn, args.question, args.top_k)
    conn.close()
    for row in rows:
        print(f"{row['score']:.4f} [{row['source_table']}:{row['source_pk']}] {row['title']}")
        print(row["snippet"])
        print()


if __name__ == "__main__":
    main()
