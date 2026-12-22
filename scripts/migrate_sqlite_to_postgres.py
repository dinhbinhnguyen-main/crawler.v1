"""
One-shot idempotent migration script: SQLite (bin/database/database.db) -> PostgreSQL (DATABASE_URL).
Also backfills content_hash, lead_score, and filter_tags for existing articles.
"""
import argparse
import os
import sqlite3
import sys

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from src.constants import DB_PATH, DATABASE_URL
from src.database.manager_database import DatabaseManager
from src.entities import Articles, BlacklistAuthorIds, BlacklistPhones
from src.repositories.manager_repositories import RepositoryManager
from src.robot.extractor import Extractor


def migrate(sqlite_path: str, target_url: str) -> None:
    if not os.path.exists(sqlite_path):
        print(f"❌ SQLite file not found: {sqlite_path}")
        sys.exit(1)
    if target_url.startswith("sqlite"):
        print("❌ Target DATABASE_URL is still SQLite. Please set a PostgreSQL DATABASE_URL in .env or --pg-url.")
        sys.exit(1)

    print(f"📂 Source SQLite : {sqlite_path}")
    print(f"🐘 Target Postgres: {target_url.split('@')[-1]}")

    src_conn = sqlite3.connect(sqlite_path)
    src_conn.row_factory = sqlite3.Row
    db_manager = DatabaseManager(database_url=target_url)
    repo_manager = RepositoryManager(db_manager=db_manager)
    extractor = Extractor({"positive": [], "negative": []})

    # 1. Blacklist phones
    phone_rows = src_conn.execute("SELECT * FROM blacklist_phones").fetchall()
    phone_ok = 0
    for row in phone_rows:
        entity = BlacklistPhones(
            id=row["id"],
            phone_number=row["phone_number"],
            created_at=row["created_at"],
            updated_at=row["updated_at"],
        )
        if repo_manager.blacklist_phones.insert(entity):
            phone_ok += 1

    # 2. Blacklist author IDs
    author_rows = src_conn.execute("SELECT * FROM blacklist_author_ids").fetchall()
    author_ok = 0
    for row in author_rows:
        entity = BlacklistAuthorIds(
            id=row["id"],
            author_id=row["author_id"],
            created_at=row["created_at"],
            updated_at=row["updated_at"],
        )
        if repo_manager.blacklist_authors.insert(entity):
            author_ok += 1

    # 3. Articles (with backfill for lead_score, filter_tags, content_hash)
    article_rows = src_conn.execute("SELECT * FROM articles").fetchall()
    author_counts: dict[str, int] = {}
    phone_counts: dict[str, int] = {}
    for row in article_rows:
        aid = row["author_id"] or ""
        if aid and aid != "unknown_uid":
            author_counts[aid] = author_counts.get(aid, 0) + 1
        for p in (row["phone_number"] or "").split(","):
            p_clean = p.strip()
            if p_clean:
                phone_counts[p_clean] = phone_counts.get(p_clean, 0) + 1

    article_ok = 0
    for row in article_rows:
        keys = set(row.keys())
        content = row["article_content"] or ""
        author_id = row["author_id"] or ""
        phones = [p.strip() for p in (row["phone_number"] or "").split(",") if p.strip()]
        if not phones and content:
            phones = extractor.extract_phones(content)
        phone_str = ", ".join(phones) if phones else (row["phone_number"] or "")

        content_hash = (row["content_hash"] if "content_hash" in keys else "") or extractor.compute_content_hash(
            content, author_id, phones
        )
        if "lead_score" in keys and row["lead_score"] is not None:
            lead_score = int(row["lead_score"])
            filter_tags = row["filter_tags"] if "filter_tags" in keys else ""
        else:
            a_cnt = max(0, author_counts.get(author_id, 1) - 1)
            p_cnt = max([0] + [max(0, phone_counts.get(p, 1) - 1) for p in phones])
            lead_score, filter_tags = Extractor.score_article(content, author_id, phones, a_cnt, p_cnt)

        entity = Articles(
            id=row["id"],
            status=row["status"] if row["status"] is not None else 0,
            author_name=row["author_name"] or "",
            author_id=author_id,
            phone_number=phone_str,
            article_url=row["article_url"],
            article_content=content,
            created_at=row["created_at"],
            updated_at=row["updated_at"],
            connected=row["connected"] if ("connected" in keys and row["connected"] is not None) else 0,
            lead_score=lead_score,
            filter_tags=filter_tags or "",
            content_hash=content_hash,
        )
        if repo_manager.articles.insert(entity):
            article_ok += 1

    src_conn.close()
    print(
        f"✅ Migration finished! Inserted: {article_ok}/{len(article_rows)} articles, "
        f"{phone_ok}/{len(phone_rows)} phones, {author_ok}/{len(author_rows)} author UIDs."
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Migrate SQLite database to PostgreSQL.")
    parser.add_argument("--sqlite-path", default=DB_PATH, help="Path to source SQLite database.db")
    parser.add_argument("--pg-url", default=DATABASE_URL, help="Target PostgreSQL SQLAlchemy URL")
    args = parser.parse_args()
    migrate(args.sqlite_path, args.pg_url)
