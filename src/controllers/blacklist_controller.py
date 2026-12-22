# src/controllers/blacklist_controller.py
from typing import List, Optional, Tuple
from src.services.manager_services import ServiceManager
from src.drivers.redis_driver import RedisDriver
from src.entities import BlacklistPhones, BlacklistAuthorIds
from src.robot.extractor import Extractor


class BlacklistController:
    """
    Controller responsible for handling blacklist configurations from the UI
    and keeping Redis synchronized in real time.
    """

    def __init__(self, service_manager: ServiceManager, redis_driver: Optional[RedisDriver] = None):
        self.services = service_manager
        self.redis = redis_driver

    def fetch_all_phones(self) -> List[BlacklistPhones]:
        """
        Retrieves all blacklisted phones for the UI.
        """
        return self.services.blacklists.get_all_phones()

    def add_phone(self, phone_number: str) -> Tuple[bool, str]:
        """
        Validates and adds a new phone number to the blacklist + Redis.
        """
        normalized_phone = Extractor.normalize_phone(phone_number)
        if not normalized_phone:
            return False, "Phone number cannot be empty."

        if self.services.blacklists.is_phone_blacklisted(normalized_phone):
            if self.redis:
                self.redis.add_phone(normalized_phone)
            return False, "Phone number is already in the blacklist."

        if self.services.blacklists.add_phone(normalized_phone):
            if self.redis:
                self.redis.add_phone(normalized_phone)
            return True, "Phone number successfully added to blacklist."

        return False, "Failed to add phone number."

    def remove_phone(self, phone_number: str) -> Tuple[bool, str]:
        """
        Removes a phone number from the blacklist + Redis.
        """
        normalized_phone = Extractor.normalize_phone(phone_number)
        if not normalized_phone:
            return False, "Phone number cannot be empty."

        if self.services.blacklists.remove_phone(normalized_phone):
            if self.redis:
                self.redis.remove_phone(normalized_phone)
            return True, "Phone number removed successfully."
        return False, "Failed to remove phone number."

    def fetch_all_authors(self) -> List[BlacklistAuthorIds]:
        """
        Retrieves all blacklisted author IDs for the UI.
        """
        return self.services.blacklists.get_all_authors()

    def add_author(self, author_id: str) -> Tuple[bool, str]:
        """
        Validates and adds a new author ID to the blacklist + Redis.
        """
        author_id_clean = author_id.strip()
        if not author_id_clean:
            return False, "Author ID cannot be empty."

        if author_id_clean == "unknown_uid":
            return False, "Cannot blacklist unknown_uid."

        if self.services.blacklists.is_author_blacklisted(author_id_clean):
            if self.redis:
                self.redis.add_author(author_id_clean)
            return False, "Author ID is already in the blacklist."

        if self.services.blacklists.add_author(author_id_clean):
            if self.redis:
                self.redis.add_author(author_id_clean)
            return True, "Author ID successfully added to blacklist."

        return False, "Failed to add author ID."

    def remove_author(self, author_id: str) -> Tuple[bool, str]:
        """
        Removes an author ID from the blacklist + Redis.
        """
        author_id_clean = author_id.strip()
        if not author_id_clean:
            return False, "Author ID cannot be empty."

        if self.services.blacklists.remove_author(author_id_clean):
            if self.redis:
                self.redis.remove_author(author_id_clean)
            return True, "Author ID removed successfully."
        return False, "Failed to remove author ID."
