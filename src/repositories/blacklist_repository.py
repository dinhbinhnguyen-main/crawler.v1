from typing import List, Optional
from PySide6.QtSql import QSqlQuery
from src.repositories.base_repository import BaseRepository
from src.entities import BlacklistPhones, BlacklistAuthorIds

class BlacklistPhoneRepository(BaseRepository):
    """
    Repository for managing BlacklistPhones entity operations.
    """

    def insert(self, blacklist_phone: BlacklistPhones) -> bool:
        """
        Inserts a phone number into the blacklist.
        """
        query = QSqlQuery(self.db)
        query.prepare("""
            INSERT INTO blacklist_phones (id, phone_number, created_at, updated_at)
            VALUES (:id, :phone_number, :created_at, :updated_at)
        """)
        
        for key, value in blacklist_phone.to_dict().items():
            query.bindValue(f":{key}", value)

        if not query.exec():
            self.logger.error(f"Failed to insert phone blacklist: {query.lastError().text()}")
            return False
        return True

    def get_all(self) -> List[BlacklistPhones]:
        """
        Retrieves all blacklisted phone numbers from the database.
        """
        blacklist = []
        query = QSqlQuery(self.db)
        if query.exec("SELECT * FROM blacklist_phones"):
            while query.next():
                blacklist.append(self._map_to_entity(query))
        else:
            self.logger.error(f"Failed to retrieve phone blacklists: {query.lastError().text()}")
        return blacklist

    def exists(self, phone_number: str) -> bool:
        """
        Checks if a phone number is currently blacklisted.
        """
        query = QSqlQuery(self.db)
        query.prepare("SELECT 1 FROM blacklist_phones WHERE phone_number = :phone_number")
        query.bindValue(":phone_number", phone_number)
        
        return query.exec() and query.next()

    def delete_by_phone(self, phone_number: str) -> bool:
        """
        Deletes a specific phone number from the blacklist.
        """
        query = QSqlQuery(self.db)
        query.prepare("DELETE FROM blacklist_phones WHERE phone_number = :phone_number")
        query.bindValue(":phone_number", phone_number)

        if not query.exec():
            self.logger.error(f"Failed to delete phone from blacklist: {query.lastError().text()}")
            return False
        return True

    def _map_to_entity(self, query: QSqlQuery) -> BlacklistPhones:
        """
        Maps a QSqlQuery result row to a BlacklistPhones dataclass.
        """
        return BlacklistPhones(
            id=query.value("id"),
            phone_number=query.value("phone_number"),
            created_at=query.value("created_at"),
            updated_at=query.value("updated_at")
        )

class BlacklistAuthorIdRepository(BaseRepository):
    """
    Repository for managing BlacklistAuthorIds entity operations.
    """

    def insert(self, blacklist_author: BlacklistAuthorIds) -> bool:
        """
        Inserts an author ID into the blacklist.
        """
        query = QSqlQuery(self.db)
        query.prepare("""
            INSERT INTO blacklist_author_ids (id, author_id, created_at, updated_at)
            VALUES (:id, :author_id, :created_at, :updated_at)
        """)
        
        for key, value in blacklist_author.to_dict().items():
            query.bindValue(f":{key}", value)

        if not query.exec():
            self.logger.error(f"Failed to insert author ID blacklist: {query.lastError().text()}")
            return False
        return True

    def get_all(self) -> List[BlacklistAuthorIds]:
        """
        Retrieves all blacklisted author IDs from the database.
        """
        blacklist = []
        query = QSqlQuery(self.db)
        if query.exec("SELECT * FROM blacklist_author_ids"):
            while query.next():
                blacklist.append(self._map_to_entity(query))
        else:
            self.logger.error(f"Failed to retrieve author ID blacklists: {query.lastError().text()}")
        return blacklist

    def exists(self, author_id: str) -> bool:
        """
        Checks if an author ID is currently blacklisted.
        """
        query = QSqlQuery(self.db)
        query.prepare("SELECT 1 FROM blacklist_author_ids WHERE author_id = :author_id")
        query.bindValue(":author_id", author_id)
        
        return query.exec() and query.next()

    def delete_by_author_id(self, author_id: str) -> bool:
        """
        Deletes a specific author ID from the blacklist.
        """
        query = QSqlQuery(self.db)
        query.prepare("DELETE FROM blacklist_author_ids WHERE author_id = :author_id")
        query.bindValue(":author_id", author_id)

        if not query.exec():
            self.logger.error(f"Failed to delete author ID from blacklist: {query.lastError().text()}")
            return False
        return True

    def _map_to_entity(self, query: QSqlQuery) -> BlacklistAuthorIds:
        """
        Maps a QSqlQuery result row to a BlacklistAuthorIds dataclass.
        """
        return BlacklistAuthorIds(
            id=query.value("id"),
            author_id=query.value("author_id"),
            created_at=query.value("created_at"),
            updated_at=query.value("updated_at")
        )
    