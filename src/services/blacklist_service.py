# src/services/blacklist_service.py
from typing import List
from src.repositories.manager_repositories import RepositoryManager
from src.entities import BlacklistPhones, BlacklistAuthorIds

class BlacklistService:
    """
    Service layer for managing blacklist business logic.
    """

    def __init__(self, repo_manager: RepositoryManager):
        self.phone_repo = repo_manager.blacklist_phones
        self.author_repo = repo_manager.blacklist_authors

    def add_phone(self, phone_number: str) -> bool:
        """
        Adds a phone number to the blacklist if it does not already exist.
        """
        if self.phone_repo.exists(phone_number):
            return False
            
        phone_entity = BlacklistPhones(phone_number=phone_number)
        phone_entity.mark_created()
        return self.phone_repo.insert(phone_entity)

    def get_all_phones(self) -> List[BlacklistPhones]:
        """
        Retrieves all blacklisted phone numbers.
        """
        return self.phone_repo.get_all()

    def is_phone_blacklisted(self, phone_number: str) -> bool:
        """
        Checks if a specific phone number is blacklisted.
        """
        return self.phone_repo.exists(phone_number)

    def remove_phone(self, phone_number: str) -> bool:
        """
        Removes a phone number from the blacklist.
        """
        return self.phone_repo.delete_by_phone(phone_number)

    def add_author(self, author_id: str) -> bool:
        """
        Adds an author ID to the blacklist if it does not already exist.
        """
        if self.author_repo.exists(author_id):
            return False
            
        author_entity = BlacklistAuthorIds(author_id=author_id)
        author_entity.mark_created()
        return self.author_repo.insert(author_entity)

    def get_all_authors(self) -> List[BlacklistAuthorIds]:
        """
        Retrieves all blacklisted author IDs.
        """
        return self.author_repo.get_all()

    def is_author_blacklisted(self, author_id: str) -> bool:
        """
        Checks if a specific author ID is blacklisted.
        """
        return self.author_repo.exists(author_id)

    def remove_author(self, author_id: str) -> bool:
        """
        Removes an author ID from the blacklist.
        """
        return self.author_repo.delete_by_author_id(author_id)
    