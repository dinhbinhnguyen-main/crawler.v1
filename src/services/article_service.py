# src/services/article_service.py
from typing import List, Optional, Tuple
from src.repositories.manager_repositories import RepositoryManager
from src.entities import Articles


class ArticleService:
    """
    Service layer for managing article-related business logic.
    """

    def __init__(self, repo_manager: RepositoryManager):
        self.repo = repo_manager.articles

    def create_article(
        self,
        status: int,
        author_name: str,
        author_id: str,
        phone_number: str,
        article_url: str,
        article_content: str,
        connected: int = 0,
        lead_score: int = 50,
        filter_tags: str = "",
        content_hash: str = "",
    ) -> bool:
        """
        Creates a new article entity and persists it to the database.
        """
        article = Articles(
            status=status,
            author_name=author_name,
            author_id=author_id,
            phone_number=phone_number,
            article_url=article_url,
            article_content=article_content,
            connected=connected,
            lead_score=lead_score,
            filter_tags=filter_tags,
            content_hash=content_hash,
        )
        article.mark_created()
        return self.repo.insert(article)

    def get_all_articles(self) -> List[Articles]:
        """
        Retrieves all articles.
        """
        return self.repo.get_all()

    def get_article(self, article_id: str) -> Optional[Articles]:
        """
        Retrieves a specific article by its ID.
        """
        return self.repo.get_by_id(article_id)

    def update_article(self, article: Articles) -> bool:
        """
        Updates an existing article entity.
        """
        return self.repo.update(article)

    def delete_article(self, article_id: str) -> bool:
        """
        Deletes an article by its ID.
        """
        return self.repo.delete(article_id)

    def get_paginated_articles(self, limit: int, offset: int) -> List[Articles]:
        """
        Retrieves a paginated list of articles from the repository.
        """
        return self.repo.get_articles_paginated(limit, offset)

    def update_status(self, article_id: str, status: int) -> bool:
        return self.repo.update_status(article_id, status)

    def update_connected_and_status(self, article_id: str, connected: int, status: int) -> bool:
        return self.repo.update_connected_and_status(article_id, connected, status)

    def count_articles(self) -> int:
        return self.repo.count()

    def count_distinct_posts_by_author_or_phones(self, author_id: str, phones: List[str]) -> Tuple[int, int]:
        return self.repo.count_distinct_posts_by_author_or_phones(author_id, phones)

    def restore_deleted_article(self, article_id: str) -> None:
        """
        Restores a soft-deleted article back from the pending deletions.
        """
        self.repo.restore_deleted_article(article_id)

    def commit_deletions(self) -> None:
        """
        Permanently deletes all pending articles from the database.
        """
        self.repo.commit_deletions()
