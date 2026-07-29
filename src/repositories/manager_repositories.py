from typing import Optional
from src.database.manager_database import DatabaseManager
from src.repositories.article_repository import ArticleRepository
from src.repositories.blacklist_repository import BlacklistPhoneRepository, BlacklistAuthorIdRepository

class RepositoryManager:
    """
    Centralized manager for all database repositories.
    Provides a single access point to interact with various entity repositories.
    """

    def __init__(self, db_manager: Optional[DatabaseManager] = None):
        """
        Initializes the repository manager and its associated repositories.

        Args:
            db_manager: An optional existing DatabaseManager instance. 
                        If not provided, a new instance will be created.
        """
        self.db_manager = db_manager or DatabaseManager()
        
        self.articles = ArticleRepository(self.db_manager)
        self.blacklist_phones = BlacklistPhoneRepository(self.db_manager)
        self.blacklist_authors = BlacklistAuthorIdRepository(self.db_manager)