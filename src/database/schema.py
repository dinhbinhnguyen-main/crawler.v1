# src/database/schema.py
CREATE_TABLE_SQL = """
    CREATE TABLE IF NOT EXISTS articles (
        id TEXT PRIMARY KEY,
        status INTEGER,
        author_name TEXT NOT NULL,
        author_id TEXT NOT NULL,
        phone_number TEXT NOT NULL,
        article_url TEXT NOT NULL UNIQUE,
        article_content TEXT,
        created_at TEXT NOT NULL,
        updated_at TEXT NOT NULL,
        connected INTEGER DEFAULT 0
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