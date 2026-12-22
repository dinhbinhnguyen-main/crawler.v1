from typing import List
from sqlalchemy import text
from src.repositories.base_repository import BaseRepository
from src.entities import BlacklistPhones, BlacklistAuthorIds


class BlacklistPhoneRepository(BaseRepository):
    """
    Repository for managing BlacklistPhones entity operations via SQLAlchemy.
    """

    def insert(self, blacklist_phone: BlacklistPhones) -> bool:
        """
        Inserts a phone number into the blacklist.
        """
        sql = text("""
            INSERT INTO blacklist_phones (id, phone_number, created_at, updated_at)
            VALUES (:id, :phone_number, :created_at, :updated_at)
            ON CONFLICT (phone_number) DO NOTHING
        """)
        try:
            with self.engine.begin() as conn:
                result = conn.execute(sql, blacklist_phone.to_dict())
                return result.rowcount > 0
        except Exception as e:
            self.logger.error(f"Failed to insert phone blacklist: {e}")
            return False

    def get_all(self) -> List[BlacklistPhones]:
        """
        Retrieves all blacklisted phone numbers from the database.
        """
        blacklist = []
        try:
            with self.engine.connect() as conn:
                for row in conn.execute(text("SELECT * FROM blacklist_phones")):
                    blacklist.append(self._map_to_entity(row))
        except Exception as e:
            self.logger.error(f"Failed to retrieve phone blacklists: {e}")
        return blacklist

    def exists(self, phone_number: str) -> bool:
        """
        Checks if a phone number is currently blacklisted.
        """
        try:
            with self.engine.connect() as conn:
                row = conn.execute(
                    text("SELECT 1 FROM blacklist_phones WHERE phone_number = :phone_number"),
                    {"phone_number": phone_number},
                ).fetchone()
                return row is not None
        except Exception as e:
            self.logger.error(f"Failed to check phone blacklist: {e}")
            return False

    def delete_by_phone(self, phone_number: str) -> bool:
        """
        Deletes a specific phone number from the blacklist.
        """
        try:
            with self.engine.begin() as conn:
                conn.execute(
                    text("DELETE FROM blacklist_phones WHERE phone_number = :phone_number"),
                    {"phone_number": phone_number},
                )
            return True
        except Exception as e:
            self.logger.error(f"Failed to delete phone from blacklist: {e}")
            return False

    def _map_to_entity(self, row) -> BlacklistPhones:
        m = row._mapping
        return BlacklistPhones(
            id=m["id"],
            phone_number=m["phone_number"],
            created_at=m["created_at"],
            updated_at=m["updated_at"],
        )


class BlacklistAuthorIdRepository(BaseRepository):
    """
    Repository for managing BlacklistAuthorIds entity operations via SQLAlchemy.
    """

    def insert(self, blacklist_author: BlacklistAuthorIds) -> bool:
        """
        Inserts an author ID into the blacklist.
        """
        sql = text("""
            INSERT INTO blacklist_author_ids (id, author_id, created_at, updated_at)
            VALUES (:id, :author_id, :created_at, :updated_at)
            ON CONFLICT (author_id) DO NOTHING
        """)
        try:
            with self.engine.begin() as conn:
                result = conn.execute(sql, blacklist_author.to_dict())
                return result.rowcount > 0
        except Exception as e:
            self.logger.error(f"Failed to insert author ID blacklist: {e}")
            return False

    def get_all(self) -> List[BlacklistAuthorIds]:
        """
        Retrieves all blacklisted author IDs from the database.
        """
        blacklist = []
        try:
            with self.engine.connect() as conn:
                for row in conn.execute(text("SELECT * FROM blacklist_author_ids")):
                    blacklist.append(self._map_to_entity(row))
        except Exception as e:
            self.logger.error(f"Failed to retrieve author ID blacklists: {e}")
        return blacklist

    def exists(self, author_id: str) -> bool:
        """
        Checks if an author ID is currently blacklisted.
        """
        try:
            with self.engine.connect() as conn:
                row = conn.execute(
                    text("SELECT 1 FROM blacklist_author_ids WHERE author_id = :author_id"),
                    {"author_id": author_id},
                ).fetchone()
                return row is not None
        except Exception as e:
            self.logger.error(f"Failed to check author ID blacklist: {e}")
            return False

    def delete_by_author_id(self, author_id: str) -> bool:
        """
        Deletes a specific author ID from the blacklist.
        """
        try:
            with self.engine.begin() as conn:
                conn.execute(
                    text("DELETE FROM blacklist_author_ids WHERE author_id = :author_id"),
                    {"author_id": author_id},
                )
            return True
        except Exception as e:
            self.logger.error(f"Failed to delete author ID from blacklist: {e}")
            return False

    def _map_to_entity(self, row) -> BlacklistAuthorIds:
        m = row._mapping
        return BlacklistAuthorIds(
            id=m["id"],
            author_id=m["author_id"],
            created_at=m["created_at"],
            updated_at=m["updated_at"],
        )
