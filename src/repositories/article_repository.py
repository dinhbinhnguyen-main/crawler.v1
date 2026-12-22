from typing import List, Optional, Tuple
from sqlalchemy import text
from src.repositories.base_repository import BaseRepository
from src.entities import Articles


class ArticleRepository(BaseRepository):
    """
    Repository for managing Articles entity CRUD operations via SQLAlchemy.
    """

    def __init__(self, db_manager):
        super().__init__(db_manager)
        self.pending_deletions = set()

    def insert(self, article: Articles) -> bool:
        """
        Inserts a new article entity into the database (ignores duplicate article_url).
        """
        sql = text("""
            INSERT INTO articles (
                id, status, author_name, author_id, phone_number,
                article_url, article_content, created_at, updated_at,
                connected, lead_score, filter_tags, content_hash
            )
            VALUES (
                :id, :status, :author_name, :author_id, :phone_number,
                :article_url, :article_content, :created_at, :updated_at,
                :connected, :lead_score, :filter_tags, :content_hash
            )
            ON CONFLICT (article_url) DO NOTHING
        """)
        try:
            with self.engine.begin() as conn:
                result = conn.execute(sql, article.to_dict())
                if result.rowcount == 0:
                    self.logger.debug(
                        f"Article already exists in database (duplicate URL: {article.article_url}). Skipped."
                    )
                    return False
                return True
        except Exception as e:
            self.logger.error(f"Failed to insert article: {e}")
            return False

    def get_by_id(self, article_id: str) -> Optional[Articles]:
        """
        Retrieves an article by its unique ID.
        """
        if article_id in self.pending_deletions:
            return None
        sql = text("SELECT * FROM articles WHERE id = :id")
        with self.engine.connect() as conn:
            row = conn.execute(sql, {"id": article_id}).fetchone()
            return self._map_to_entity(row) if row else None

    def get_all(self) -> List[Articles]:
        """
        Retrieves all articles from the database.
        """
        articles = []
        sql = text("SELECT * FROM articles")
        try:
            with self.engine.connect() as conn:
                for row in conn.execute(sql):
                    entity = self._map_to_entity(row)
                    if entity.id not in self.pending_deletions:
                        articles.append(entity)
        except Exception as e:
            self.logger.error(f"Failed to retrieve all articles: {e}")
        return articles

    def update(self, article: Articles) -> bool:
        """
        Updates an existing article entity.
        """
        article.touch()
        sql = text("""
            UPDATE articles
            SET status = :status,
                author_name = :author_name,
                author_id = :author_id,
                phone_number = :phone_number,
                article_url = :article_url,
                article_content = :article_content,
                connected = :connected,
                lead_score = :lead_score,
                filter_tags = :filter_tags,
                content_hash = :content_hash,
                updated_at = :updated_at
            WHERE id = :id
        """)
        try:
            with self.engine.begin() as conn:
                conn.execute(sql, article.to_dict())
            return True
        except Exception as e:
            self.logger.error(f"Failed to update article: {e}")
            return False

    def delete(self, article_id: str) -> bool:
        """
        Marks an article as pending deletion instead of immediate database deletion.
        """
        self.pending_deletions.add(article_id)
        return True

    def restore_deleted_article(self, article_id: str) -> None:
        """
        Removes an article from the pending deletions list.
        """
        self.pending_deletions.discard(article_id)

    def commit_deletions(self) -> None:
        """
        Permanently deletes all pending deletions from the database.
        """
        if not self.pending_deletions:
            return

        ids_list = list(self.pending_deletions)
        chunk_size = 500
        try:
            with self.engine.begin() as conn:
                for i in range(0, len(ids_list), chunk_size):
                    chunk = ids_list[i : i + chunk_size]
                    placeholders = ",".join(f":id{idx}" for idx in range(len(chunk)))
                    params = {f"id{idx}": entity_id for idx, entity_id in enumerate(chunk)}
                    conn.execute(text(f"DELETE FROM articles WHERE id IN ({placeholders})"), params)
            self.pending_deletions.clear()
        except Exception as e:
            self.logger.error(f"Failed to commit batch deletion: {e}")

    def _map_to_entity(self, row) -> Articles:
        """
        Maps a SQLAlchemy row to an Articles dataclass.
        """
        m = row._mapping
        return Articles(
            id=m["id"],
            status=m["status"] if m["status"] is not None else 0,
            author_name=m["author_name"] or "",
            author_id=m["author_id"] or "",
            phone_number=m["phone_number"] or "",
            article_url=m["article_url"] or "",
            article_content=m["article_content"] or "",
            connected=m["connected"] if m.get("connected") is not None else 0,
            lead_score=m["lead_score"] if m.get("lead_score") is not None else 50,
            filter_tags=m.get("filter_tags") or "",
            content_hash=m.get("content_hash") or "",
            created_at=m["created_at"] or "",
            updated_at=m["updated_at"] or "",
        )

    def get_articles_paginated(self, limit: int, offset: int) -> List[Articles]:
        """
        Retrieves paginated articles sorted by highest lead_score first, then newest created_at.
        """
        articles = []
        params = {"limit": limit, "offset": offset}

        if self.pending_deletions:
            placeholders = ",".join(f":id{idx}" for idx in range(len(self.pending_deletions)))
            for idx, entity_id in enumerate(self.pending_deletions):
                params[f"id{idx}"] = entity_id
            sql = text(
                f"SELECT * FROM articles WHERE id NOT IN ({placeholders}) "
                f"ORDER BY lead_score DESC, created_at DESC LIMIT :limit OFFSET :offset"
            )
        else:
            sql = text(
                "SELECT * FROM articles ORDER BY lead_score DESC, created_at DESC LIMIT :limit OFFSET :offset"
            )

        try:
            with self.engine.connect() as conn:
                for row in conn.execute(sql, params):
                    articles.append(self._map_to_entity(row))
        except Exception as e:
            self.logger.error(f"Failed to retrieve paginated articles: {e}")

        return articles

    def update_status(self, article_id: str, status: int) -> bool:
        """
        Updates the status of an article.
        """
        sql = text("UPDATE articles SET status = :status WHERE id = :id")
        try:
            with self.engine.begin() as conn:
                conn.execute(sql, {"status": status, "id": article_id})
            return True
        except Exception as e:
            self.logger.error(f"Failed to update article status: {e}")
            return False

    def update_connected_and_status(self, article_id: str, connected: int, status: int) -> bool:
        """
        Updates both the status and the connected fields of an article.
        """
        sql = text("UPDATE articles SET status = :status, connected = :connected WHERE id = :id")
        try:
            with self.engine.begin() as conn:
                conn.execute(sql, {"status": status, "connected": connected, "id": article_id})
            return True
        except Exception as e:
            self.logger.error(f"Failed to update article connected and status: {e}")
            return False

    def count(self) -> int:
        try:
            with self.engine.connect() as conn:
                if self.pending_deletions:
                    placeholders = ",".join(f":id{idx}" for idx in range(len(self.pending_deletions)))
                    params = {f"id{idx}": entity_id for idx, entity_id in enumerate(self.pending_deletions)}
                    sql = text(f"SELECT COUNT(id) FROM articles WHERE id NOT IN ({placeholders})")
                    val = conn.execute(sql, params).scalar()
                else:
                    val = conn.execute(text("SELECT COUNT(id) FROM articles")).scalar()
                return int(val or 0)
        except Exception as e:
            self.logger.error(f"Failed to count articles: {e}")
            return 0

    def count_distinct_posts_by_author_or_phones(self, author_id: str, phones: List[str]) -> Tuple[int, int]:
        """
        Counts existing articles for the given author_id and phone numbers to detect repeat posters/brokers.
        Returns (author_post_count, max_phone_post_count).
        """
        author_count = 0
        phone_count = 0
        try:
            with self.engine.connect() as conn:
                if author_id and author_id != "unknown_uid":
                    val = conn.execute(
                        text("SELECT COUNT(id) FROM articles WHERE author_id = :author_id"),
                        {"author_id": author_id},
                    ).scalar()
                    author_count = int(val or 0)

                for phone in phones:
                    if not phone:
                        continue
                    val = conn.execute(
                        text("SELECT COUNT(id) FROM articles WHERE phone_number LIKE :pattern"),
                        {"pattern": f"%{phone}%"},
                    ).scalar()
                    phone_count = max(phone_count, int(val or 0))
        except Exception as e:
            self.logger.error(f"Failed to count posts by author/phone: {e}")
        return author_count, phone_count
