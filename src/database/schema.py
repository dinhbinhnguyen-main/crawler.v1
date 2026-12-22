# src/database/schema.py
CREATE_TABLE_SQL = """
    CREATE TABLE IF NOT EXISTS articles (
        id TEXT PRIMARY KEY,
        status INTEGER DEFAULT 0,
        author_name TEXT NOT NULL,
        author_id TEXT NOT NULL,
        phone_number TEXT NOT NULL,
        article_url TEXT NOT NULL UNIQUE,
        article_content TEXT,
        created_at TEXT NOT NULL,
        updated_at TEXT NOT NULL,
        connected INTEGER DEFAULT 0,
        lead_score INTEGER DEFAULT 50,
        filter_tags TEXT DEFAULT '',
        content_hash TEXT DEFAULT ''
    );

    CREATE TABLE IF NOT EXISTS blacklist_phones (
        id TEXT PRIMARY KEY,
        phone_number TEXT NOT NULL UNIQUE,
        created_at TEXT NOT NULL,
        updated_at TEXT NOT NULL
    );

    CREATE TABLE IF NOT EXISTS blacklist_author_ids (
        id TEXT PRIMARY KEY,
        author_id TEXT NOT NULL UNIQUE,
        created_at TEXT NOT NULL,
        updated_at TEXT NOT NULL
    );
"""

CREATE_INDEX_SQL = """
    CREATE INDEX IF NOT EXISTS idx_articles_score_created ON articles (lead_score DESC, created_at DESC);
    CREATE INDEX IF NOT EXISTS idx_articles_author_id ON articles (author_id);
    CREATE INDEX IF NOT EXISTS idx_articles_phone_number ON articles (phone_number);
    CREATE INDEX IF NOT EXISTS idx_articles_content_hash ON articles (content_hash);
    CREATE INDEX IF NOT EXISTS idx_articles_status ON articles (status);
"""
