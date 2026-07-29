# src/services/manager_services.py
from src.repositories.manager_repositories import RepositoryManager
from src.services.article_service import ArticleService
from src.services.blacklist_service import BlacklistService

class ServiceManager:
    """
    Centralized manager for all business logic services.
    Provides a single access point for controllers to interact with application logic.
    """

    def __init__(self, repo_manager: RepositoryManager):
        """
        Initializes the service manager with the necessary data repositories.
        """
        self.repo_manager = repo_manager
        
        self.articles = ArticleService(self.repo_manager)
        self.blacklists = BlacklistService(self.repo_manager)