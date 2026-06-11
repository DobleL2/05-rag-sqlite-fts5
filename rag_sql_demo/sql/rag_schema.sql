PRAGMA foreign_keys = ON;

DROP TRIGGER IF EXISTS rag_chunks_ai;
DROP TRIGGER IF EXISTS rag_chunks_au;
DROP TRIGGER IF EXISTS rag_chunks_ad;
DROP TABLE IF EXISTS rag_chunks_fts;
DROP TABLE IF EXISTS rag_chunks;

CREATE TABLE rag_chunks (
    id INTEGER PRIMARY KEY,
    source_table TEXT NOT NULL,
    source_pk TEXT NOT NULL,
    document_type TEXT NOT NULL,
    visibility_scope TEXT NOT NULL DEFAULT 'public',
    title TEXT,
    chunk_text TEXT NOT NULL,
    tags_text TEXT,
    metadata_json TEXT NOT NULL DEFAULT '{}',
    checksum TEXT NOT NULL,
    updated_at TEXT NOT NULL DEFAULT (datetime('now')),
    UNIQUE (source_table, source_pk, document_type)
);

CREATE VIRTUAL TABLE rag_chunks_fts USING fts5(
    title,
    chunk_text,
    tags_text,
    content='rag_chunks',
    content_rowid='id',
    tokenize='unicode61 remove_diacritics 2'
);

CREATE TRIGGER rag_chunks_ai AFTER INSERT ON rag_chunks BEGIN
    INSERT INTO rag_chunks_fts(rowid, title, chunk_text, tags_text)
    VALUES (new.id, new.title, new.chunk_text, new.tags_text);
END;

CREATE TRIGGER rag_chunks_au AFTER UPDATE ON rag_chunks BEGIN
    INSERT INTO rag_chunks_fts(rag_chunks_fts, rowid, title, chunk_text, tags_text)
    VALUES('delete', old.id, old.title, old.chunk_text, old.tags_text);
    INSERT INTO rag_chunks_fts(rowid, title, chunk_text, tags_text)
    VALUES (new.id, new.title, new.chunk_text, new.tags_text);
END;

CREATE TRIGGER rag_chunks_ad AFTER DELETE ON rag_chunks BEGIN
    INSERT INTO rag_chunks_fts(rag_chunks_fts, rowid, title, chunk_text, tags_text)
    VALUES('delete', old.id, old.title, old.chunk_text, old.tags_text);
END;

CREATE INDEX idx_rag_chunks_source ON rag_chunks(source_table, source_pk);
CREATE INDEX idx_rag_chunks_type ON rag_chunks(document_type);
CREATE INDEX idx_rag_chunks_visibility ON rag_chunks(visibility_scope);
