from typing import List, Optional
from PySide6.QtSql import QSqlQuery
from src.repositories.base_repository import BaseRepository
from src.entities import Articles

class ArticleRepository(BaseRepository):
    """
    Repository for managing Articles entity CRUD operations.
    """

    def __init__(self, db_manager):
        super().__init__(db_manager)
        self.pending_deletions = set()

    def insert(self, article: Articles) -> bool:
        """
        Inserts a new article entity into the database.
        """
        query = QSqlQuery(self.db)
        query.prepare("""
            INSERT OR IGNORE INTO articles (id, status, author_name, author_id, phone_number, article_url, article_content, created_at, updated_at, connected)
            VALUES (:id, :status, :author_name, :author_id, :phone_number, :article_url, :article_content, :created_at, :updated_at, :connected)
        """)
        
        for key, value in article.to_dict().items():
            query.bindValue(f":{key}", value)

        if not query.exec():
            error_text = query.lastError().text()
            if "UNIQUE constraint failed" in error_text:
                self.logger.debug(f"Article already exists in database (duplicate URL: {article.article_url}). Skipped.")
            else:
                self.logger.error(f"Failed to insert article: {error_text}")
            return False

        if query.numRowsAffected() == 0:
            self.logger.debug(f"Article already exists in database (duplicate URL: {article.article_url}). Skipped.")
            return False

        return True

    def get_by_id(self, article_id: str) -> Optional[Articles]:
        """
        Retrieves an article by its unique ID.
        """
        if article_id in self.pending_deletions:
            return None
        query = QSqlQuery(self.db)
        query.prepare("SELECT * FROM articles WHERE id = :id")
        query.bindValue(":id", article_id)

        if query.exec() and query.next():
            return self._map_to_entity(query)
        return None

    def get_all(self) -> List[Articles]:
        """
        Retrieves all articles from the database.
        """
        articles = []
        query = QSqlQuery(self.db)
        if query.exec("SELECT * FROM articles"):
            while query.next():
                entity = self._map_to_entity(query)
                if entity.id not in self.pending_deletions:
                    articles.append(entity)
        else:
            self.logger.error(f"Failed to retrieve all articles: {query.lastError().text()}")
        return articles

    def update(self, article: Articles) -> bool:
        """
        Updates an existing article entity.
        """
        article.touch()
        query = QSqlQuery(self.db)
        query.prepare("""
            UPDATE articles 
            SET status = :status,
                author_name = :author_name, 
                author_id = :author_id, 
                phone_number = :phone_number, 
                article_url = :article_url, 
                article_content = :article_content, 
                connected = :connected,
                updated_at = :updated_at
            WHERE id = :id
        """)

        for key, value in article.to_dict().items():
            query.bindValue(f":{key}", value)

        if not query.exec():
            self.logger.error(f"Failed to update article: {query.lastError().text()}")
            return False
        return True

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
            
        query = QSqlQuery(self.db)
        ids_list = list(self.pending_deletions)
        chunk_size = 500
        for i in range(0, len(ids_list), chunk_size):
            chunk = ids_list[i : i + chunk_size]
            placeholders = ",".join(f":id{idx}" for idx in range(len(chunk)))
            query.prepare(f"DELETE FROM articles WHERE id IN ({placeholders})")
            for idx, entity_id in enumerate(chunk):
                query.bindValue(f":id{idx}", entity_id)
            if not query.exec():
                self.logger.error(f"Failed to commit batch deletion: {query.lastError().text()}")
        self.pending_deletions.clear()

    def _map_to_entity(self, query: QSqlQuery) -> Articles:
        """
        Maps a QSqlQuery result row to an Articles dataclass.
        """
        return Articles(
            id=query.value("id"),
            status=query.value("status"),
            author_name=query.value("author_name"),
            author_id=query.value("author_id"),
            phone_number=query.value("phone_number"),
            article_url=query.value("article_url"),
            article_content=query.value("article_content"),
            connected=query.value("connected") if query.value("connected") is not None else 0,
            created_at=query.value("created_at"),
            updated_at=query.value("updated_at")
        )
    
    def get_articles_paginated(self, limit: int, offset: int) -> List[Articles]:
        """
        Retrieves a list of articles from the database with pagination support.

        Fetches records sorted by creation date in descending order to ensure 
        the most recent articles appear first.

        Args:
            limit (int): The maximum number of records to retrieve.
            offset (int): The starting index from which to begin retrieval.

        Returns:
            List[Articles]: A list of article entities matching the criteria.
        """
        articles = []
        query = QSqlQuery(self.db)
        
        if self.pending_deletions:
            placeholders = ",".join(f":id{idx}" for idx in range(len(self.pending_deletions)))
            sql = f"SELECT * FROM articles WHERE id NOT IN ({placeholders}) ORDER BY author_name ASC LIMIT :limit OFFSET :offset"
            query.prepare(sql)
            for idx, entity_id in enumerate(self.pending_deletions):
                query.bindValue(f":id{idx}", entity_id)
        else:
            query.prepare("SELECT * FROM articles ORDER BY author_name ASC LIMIT :limit OFFSET :offset")
            
        query.bindValue(":limit", limit)
        query.bindValue(":offset", offset)

        if query.exec():
            while query.next():
                articles.append(self._map_to_entity(query))
        else:
            self.logger.error(f"Failed to retrieve paginated articles: {query.lastError().text()}")
            
        return articles
    
    def update_status(self, article_id: str, status: int) -> bool:
        """
        Updates the status of an article.
        """
        query = QSqlQuery(self.db)
        query.prepare("UPDATE articles SET status = :status WHERE id = :id")
        query.bindValue(":status", status)
        query.bindValue(":id", article_id)

        if not query.exec():
            self.logger.error(f"Failed to update article status: {query.lastError().text()}")
            return False
        return True

    def update_connected_and_status(self, article_id: str, connected: int, status: int) -> bool:
        """
        Updates both the status and the connected fields of an article.
        """
        query = QSqlQuery(self.db)
        query.prepare("UPDATE articles SET status = :status, connected = :connected WHERE id = :id")
        query.bindValue(":status", status)
        query.bindValue(":connected", connected)
        query.bindValue(":id", article_id)

        if not query.exec():
            self.logger.error(f"Failed to update article connected and status: {query.lastError().text()}")
            return False
        return True
    
    def count(self) -> int:
        query = QSqlQuery(self.db)
        if self.pending_deletions:
            placeholders = ",".join(f":id{idx}" for idx in range(len(self.pending_deletions)))
            sql = f"SELECT COUNT(id) FROM articles WHERE id NOT IN ({placeholders})"
            query.prepare(sql)
            for idx, entity_id in enumerate(self.pending_deletions):
                query.bindValue(f":id{idx}", entity_id)
            if query.exec() and query.next():
                return query.value(0)
        else:
            if query.exec("SELECT COUNT(id) FROM articles") and query.next():
                return query.value(0)
        return 0