# src/controllers/article_controller.py
from typing import List, Tuple
from src.services.manager_services import ServiceManager
from src.entities import Articles
from src.drivers.redis_driver import RedisDriver
from src.robot.extractor import Extractor
from src.constants import BLOCKED_AUTHOR_NAMES

class ArticleController:
    """
    Controller responsible for handling article-related requests from the UI or workers.
    """

    def __init__(self, service_manager: ServiceManager, redis_driver: RedisDriver):
        self.services = service_manager
        self.redis = redis_driver

    def fetch_all_articles(self) -> List[Articles]:
        """
        Retrieves all articles to populate the table views.
        """
        return self.services.articles.get_all_articles()

    def process_new_article(self, author_name: str, author_id: str, url: str, content: str) -> Tuple[bool, str]:
        """
        Processes a newly crawled article, checking against the blacklist before saving.
        
        Returns:
            Tuple[bool, str]: A success flag and a status message for the UI.
        """
        if not url.strip():
            return False, "Article URL cannot be empty."

        if author_name and author_name.strip().lower() in BLOCKED_AUTHOR_NAMES:
            return False, f"Author '{author_name}' is blocked/anonymous. Article ignored."

        if self.services.blacklists.is_author_blacklisted(author_id):
            return False, f"Author ID {author_id} is blacklisted. Article ignored."

        # Extract phone numbers from content if present
        extractor = Extractor({"positive": [], "negative": []})
        phones = extractor.extract_phones(content)
        phone_number = ", ".join(phones)
        content_hash = extractor.compute_content_hash(content, author_id, phones)
        author_count, phone_count = self.services.articles.count_distinct_posts_by_author_or_phones(
            author_id, phones
        )
        lead_score, filter_tags = Extractor.score_article(
            content=content,
            author_id=author_id,
            phones=phones,
            author_post_count=author_count,
            phone_post_count=phone_count,
        )

        success = self.services.articles.create_article(
            status=0,
            author_name=author_name,
            author_id=author_id,
            phone_number=phone_number,
            article_url=url,
            article_content=content,
            lead_score=lead_score,
            filter_tags=filter_tags,
            content_hash=content_hash,
        )
        
        if success:
            return True, "Article saved successfully."
        return False, "Database error: Failed to save article or URL already exists."

    def delete_article(self, article_id: str) -> Tuple[bool, str]:
        """
        Deletes an article requested by the UI.
        """
        if self.services.articles.delete_article(article_id):
            return True, "Article deleted successfully."
        return False, "Failed to delete article."
    
    def fetch_articles_paginated(self, limit: int, offset: int) -> List[Articles]:
        """
        Retrieves a specific page of articles to populate the table views.
        """
        return self.services.articles.get_paginated_articles(limit, offset)
    
    def update_status(self, article_id: str, status: int) -> bool:
        return self.services.articles.update_status(article_id, status)
    
    def update_connected_and_status(self, article_id: str, connected: int, status: int) -> bool:
        return self.services.articles.update_connected_and_status(article_id, connected, status)
    
    def get_total_articles_count(self) -> int:
        return self.services.articles.count_articles()
    
    def delete_articles_by_authors_and_phones(self, author_ids: list, phone_numbers: list) -> Tuple[int, List[Articles]]:
        if not author_ids and not phone_numbers:
            return 0, []
            
        all_articles = self.fetch_all_articles()
        deleted_articles = []
        
        for article in all_articles:
            a_id = str(getattr(article, "author_id", "")).strip()
            p_raw = str(getattr(article, "phone_number", "")).strip()
            article_phones = {p.strip() for p in p_raw.split(",") if p.strip()}
            status = int(getattr(article, "status", 0))
            if status == 1:
                continue

            if (a_id and a_id in author_ids) or (article_phones & set(phone_numbers)):
                if self.delete_article(article.id)[0]:
                    deleted_articles.append(article)
                    
        return len(deleted_articles), deleted_articles

    def restore_deleted_article(self, article_id: str) -> None:
        """
        Restores a soft-deleted article.
        """
        self.services.articles.restore_deleted_article(article_id)

    def commit_deletions(self) -> None:
        """
        Triggers the database layer to execute pending deletions.
        """
        self.services.articles.commit_deletions()