from typing import List, Optional
from PySide6.QtSql import QSqlQuery
from src.repositories.base_repository import BaseRepository
from src.entities import Articles

class ArticleRepository(BaseRepository):
    """
    Repository for managing Articles entity CRUD operations.
    """

    def insert(self, article: Articles) -> bool:
        """
        Inserts a new article entity into the database.
        """
        query = QSqlQuery(self.db)
        query.prepare("""
            INSERT INTO articles (id, status, author_name, author_id, phone_number, article_url, article_content, created_at, updated_at)
            VALUES (:id, :status, :author_name, :author_id, :phone_number, :article_url, :article_content, :created_at, :updated_at)
        """)
        
        for key, value in article.to_dict().items():
            query.bindValue(f":{key}", value)

        if not query.exec():
            self.logger.error(f"Failed to insert article: {query.lastError().text()}")
            return False
        return True

    def get_by_id(self, article_id: str) -> Optional[Articles]:
        """
        Retrieves an article by its unique ID.
        """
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
                articles.append(self._map_to_entity(query))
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
        Deletes an article by its ID.
        """
        query = QSqlQuery(self.db)
        query.prepare("DELETE FROM articles WHERE id = :id")
        query.bindValue(":id", article_id)

        if not query.exec():
            self.logger.error(f"Failed to delete article: {query.lastError().text()}")
            return False
        return True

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
        
        # query.prepare("SELECT * FROM articles ORDER BY created_at DESC LIMIT :limit OFFSET :offset")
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
    
    def count(self) -> int:
        query = QSqlQuery(self.db)
        if query.exec("SELECT COUNT(id) FROM articles") and query.next():
            return query.value(0)
        return 0